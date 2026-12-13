from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.contracts import (
    AnalysisResult,
    Explanation,
    InputType,
    ModuleStatus,
    SanitizedInput,
    Verdict,
)
from backend.app.api.deps import get_current_user
from backend.app.db.database import get_db
from backend.app.db.models import Submission, User
from backend.app.db.review import add_review_item
from backend.app.gateway import pii
from backend.app.gateway.pipeline import (
    GATEWAY_STUBS,
    UNSUPPORTED_LANGUAGE_WARNING,
    prepare_image,
    prepare_text,
    prepare_url,
)
from backend.app.gateway.url_guard import URLFetchNotImplemented
from backend.app.modules.fusion import MeanStubFuser
from backend.app.orchestrator import Orchestrator
from backend.app.registry import ModuleRegistry
from backend.app.rules import evaluate_verdict

router = APIRouter(prefix="/api/v1")
MAX_TEXT_CHARS = 20_000
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def _read_hmac_key() -> bytes:
    value = os.getenv("INVESTIGAZE_HMAC_KEY", "development-only-change-me")
    return value.encode("utf-8")


def _content_hmac(raw: bytes) -> str:
    return hmac.new(_read_hmac_key(), raw, hashlib.sha256).hexdigest()


def _image_format(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _explanation(
    verdict: Verdict, abstain_reason: str | None, reasons: tuple[str, ...]
) -> Explanation:
    if verdict == Verdict.ABSTAIN:
        summary = "The prototype cannot produce an advisory risk assessment for this submission."
        next_steps = ("Provide supported text or an image with analyzable content.",)
    elif verdict == Verdict.LIKELY_DECEPTIVE:
        summary = "Placeholder rules indicate elevated risk; this is not proof of deception."
        next_steps = ("Verify the claims independently and consult primary sources.",)
    elif verdict == Verdict.LIKELY_AUTHENTIC:
        summary = "Placeholder rules indicate lower risk; this is not proof of authenticity."
        next_steps = ("Check the original publisher and supporting evidence.",)
    else:
        summary = "The available signals are inconclusive and require independent verification."
        next_steps = ("Compare the claim with credible primary sources.",)
    limitation = (
        "All current analysis modules and fusion are stubs; thresholds are placeholders, not validated.",
        "Outputs are advisory and do not prove fraud, falsity, or authorship.",
    )
    all_reasons = reasons + ((abstain_reason,) if abstain_reason else ())
    return Explanation(
        summary=summary,
        reasons=all_reasons,
        next_steps=next_steps,
        limitations=limitation,
    )


def _analyse(
    item: SanitizedInput, *, language_supported: bool | None = None
) -> AnalysisResult:
    orchestrator = Orchestrator(ModuleRegistry(), MeanStubFuser())
    output = orchestrator.run(item)
    has_image_signal = any(
        result.status == ModuleStatus.OK and "image_tamper" in result.signals
        for result in output.modules
    )
    if language_supported is None and UNSUPPORTED_LANGUAGE_WARNING in item.warnings:
        language_supported = False
    decision = evaluate_verdict(
        risk_score=output.fusion.risk_score,
        modules=output.modules,
        text=item.text,
        has_image_signal=has_image_signal,
        language_supported=language_supported,
    )
    text_marks = tuple(mark for result in output.modules for mark in result.text_marks)
    hotspots = tuple(hotspot for result in output.modules for hotspot in result.hotspots)
    sources = tuple(source for result in output.modules for source in result.sources)
    attribution = next((r.attribution for r in output.modules if r.attribution), None)
    warnings = list(item.warnings) + list(output.warnings)
    if pii.IS_STUB:
        warnings.append("SIMULATED: review storage is disabled while PII scrubbing is a stub.")
    return AnalysisResult(
        request_id=item.request_id,
        created_at=datetime.now(timezone.utc),
        input_type=item.input_type,
        sanitized_text=item.text,
        verdict=decision.verdict,
        abstain_reason=decision.abstain_reason,
        risk_score=None if decision.verdict == Verdict.ABSTAIN else output.fusion.risk_score,
        ai_likelihood=output.fusion.ai_likelihood,
        attribution=attribution,
        modules=output.modules,
        text_marks=text_marks,
        hotspots=hotspots,
        sources=sources,
        explanation=_explanation(
            decision.verdict,
            decision.abstain_reason,
            tuple(f"Risk family fired: {family}." for family in decision.risk_families_firing),
        ),
        warnings=tuple(dict.fromkeys(warnings)),
        is_simulated=output.is_simulated or any(GATEWAY_STUBS.values()),
    )


@router.get("/health")
def health() -> dict[str, object]:
    registry = ModuleRegistry()
    stubs = [name for name, is_stub in GATEWAY_STUBS.items() if is_stub]
    stubs.extend(registry.stub_names())
    stubs.append("fuser.mean_stub_fuser")
    return {
        "status": "ready_with_stubs" if stubs else "ready",
        "contract_version": "0.1.0",
        "stubs": sorted(stubs),
    }


@router.post("/analyze", response_model=AnalysisResult)
async def analyze(
    input_type: Annotated[str, Form()],
    text: Annotated[str | None, Form()] = None,
    url: Annotated[str | None, Form()] = None,
    file: Annotated[UploadFile | None, File()] = None,
    consent_external_fetch: Annotated[bool, Form()] = False,
    store_for_review: Annotated[bool, Form()] = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalysisResult:
    current_user = user
    try:
        selected_type = InputType(input_type)
    except ValueError as exc:
        raise HTTPException(400, "Unsupported input_type.") from exc

    supplied = sum(value is not None for value in (text, url, file))
    if supplied != 1:
        raise HTTPException(400, "Provide exactly one of text, url, or file.")

    if selected_type == InputType.TEXT:
        if text is None or url is not None or file is not None:
            raise HTTPException(400, "Text input requires the text field only.")
        if len(text) > MAX_TEXT_CHARS:
            raise HTTPException(413, "Text exceeds the 20,000 character limit.")
        item = prepare_text(text)
        raw_content = text.encode("utf-8")
    elif selected_type == InputType.URL:
        if url is None or text is not None or file is not None:
            raise HTTPException(400, "URL input requires the url field only.")
        if not consent_external_fetch:
            raise HTTPException(400, "External URL fetching requires explicit consent.")
        try:
            item = prepare_url(url, consent_external_fetch)
        except URLFetchNotImplemented as exc:
            raise HTTPException(501, "URL fetching is not implemented in this foundation.") from exc
        except PermissionError as exc:
            raise HTTPException(400, str(exc)) from exc
        raw_content = url.encode("utf-8")
    else:
        if file is None or text is not None or url is not None:
            raise HTTPException(400, "Image input requires the file field only.")
        if selected_type not in (InputType.IMAGE, InputType.SCREENSHOT):
            raise HTTPException(400, "File input requires image or screenshot input_type.")
        raw_content = await file.read(MAX_IMAGE_BYTES + 1)
        if len(raw_content) > MAX_IMAGE_BYTES:
            raise HTTPException(413, "Image exceeds the 10 MB limit.")
        image_format = _image_format(raw_content)
        if image_format is None:
            raise HTTPException(415, "Only signature-verified JPEG, PNG, and WEBP images are accepted.")
        item = prepare_image(raw_content, image_format, selected_type)

    result = _analyse(item)
    total_latency = sum(module.latency_ms for module in result.modules)
    model_versions = {module.module.value: module.version for module in result.modules}
    submission = Submission(
        user_id=current_user.id,
        content_hmac=_content_hmac(raw_content),
        input_type=selected_type.value,
        verdict=result.verdict.value,
        risk_score=result.risk_score,
        ai_likelihood=result.ai_likelihood,
        model_versions=model_versions,
        latency_ms=total_latency,
        is_simulated=result.is_simulated,
    )
    db.add(submission)
    db.flush()
    if store_for_review and not pii.IS_STUB and result.sanitized_text is not None:
        add_review_item(db, submission.id, result.sanitized_text)
    db.commit()
    return result


@router.get("/history")
def history(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, list[dict[str, object]]]:
    current_user = user
    rows = db.scalars(
        select(Submission).where(Submission.user_id == current_user.id).order_by(Submission.created_at.desc())
    ).all()
    return {
        "records": [
            {
                "content_hmac": row.content_hmac,
                "input_type": row.input_type,
                "verdict": row.verdict,
                "risk_score": row.risk_score,
                "ai_likelihood": row.ai_likelihood,
                "is_simulated": row.is_simulated,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]
    }
