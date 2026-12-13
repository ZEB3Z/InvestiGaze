from uuid import uuid4

from backend.app.contracts import InputType, SanitizedInput
from backend.app.gateway import image_sanitize, language, ocr, pii, url_guard

UNSUPPORTED_LANGUAGE_WARNING = "GATEWAY_LANGUAGE_UNSUPPORTED"


GATEWAY_STUBS = {
    "gateway.pii": pii.IS_STUB,
    "gateway.language": language.IS_STUB,
    "gateway.ocr": ocr.IS_STUB,
    "gateway.image_sanitize": image_sanitize.IS_STUB,
    "gateway.url_guard": url_guard.IS_STUB,
}


def prepare_text(text: str) -> SanitizedInput:
    """Compose gateway steps; this is the only factory for SanitizedInput."""
    scrubbed_text, pii_warnings = pii.scrub_text(text)
    language_result = language.detect_language(scrubbed_text)
    language_warnings = language_result.warnings
    if language_result.supported is False:
        language_warnings += (UNSUPPORTED_LANGUAGE_WARNING,)
    return SanitizedInput(
        request_id=str(uuid4()),
        input_type=InputType.TEXT,
        text=scrubbed_text,
        warnings=pii_warnings + language_warnings,
    )


def prepare_image(image_bytes: bytes, image_format: str, input_type: InputType) -> SanitizedInput:
    """Compose image sanitization and OCR; image bytes remain in memory only."""
    image_result = image_sanitize.sanitize_image(image_bytes, image_format)
    extracted_text, ocr_warnings = ocr.extract_text(
        image_result.image_bytes, image_result.image_format
    )
    language_result = language.detect_language(extracted_text)
    language_warnings = language_result.warnings
    if language_result.supported is False:
        language_warnings += (UNSUPPORTED_LANGUAGE_WARNING,)
    return SanitizedInput(
        request_id=str(uuid4()),
        input_type=input_type,
        text=extracted_text,
        image_bytes=image_result.image_bytes,
        image_format=image_result.image_format,  # type: ignore[arg-type]
        warnings=image_result.warnings + ocr_warnings + language_warnings,
    )


def prepare_url(url: str, consent_external_fetch: bool) -> SanitizedInput:
    """URL path never fetches; current stub raises URLFetchNotImplemented."""
    guarded_url = url_guard.guard_url(url, consent_external_fetch)
    return SanitizedInput(
        request_id=str(uuid4()), input_type=InputType.URL, source_url=guarded_url,
        warnings=("SIMULATED: URL retrieval is not implemented.",),
    )
