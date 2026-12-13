from __future__ import annotations

import math
from datetime import datetime
from enum import StrEnum
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CONTRACT_VERSION = "0.1.0"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class InputType(StrEnum):
    TEXT = "text"
    URL = "url"
    IMAGE = "image"
    SCREENSHOT = "screenshot"


class ModuleName(StrEnum):
    LEXICAL = "lexical"
    STYLOMETRY = "stylometry"
    CONTEXTUAL = "contextual"
    WORD_MARKS = "word_marks"
    ATTRIBUTION = "attribution"
    IMAGE_FORENSICS = "image_forensics"
    CONSISTENCY = "consistency"
    RETRIEVAL = "retrieval"


class ModuleStatus(StrEnum):
    OK = "ok"
    SKIPPED = "skipped"
    ERROR = "error"


class Verdict(StrEnum):
    LIKELY_AUTHENTIC = "likely_authentic"
    NEEDS_VERIFICATION = "needs_verification"
    LIKELY_DECEPTIVE = "likely_deceptive"
    ABSTAIN = "abstain"


class SignalName(StrEnum):
    LEXICAL_DECEPTION = "lexical_deception"
    SCAM_INDICATOR_COUNT = "scam_indicator_count"
    STYLOMETRY_AI = "stylometry_ai"
    STYLOMETRY_DECEPTION = "stylometry_deception"
    CONTEXTUAL_AI = "contextual_ai"
    CONTEXTUAL_DECEPTION = "contextual_deception"
    MEAN_TOKEN_LOGPROB = "mean_token_logprob"
    BURSTINESS = "burstiness"
    IMAGE_TAMPER = "image_tamper"
    CLIP_SIMILARITY = "clip_similarity"


PROBABILITY_SIGNALS = {
    SignalName.LEXICAL_DECEPTION,
    SignalName.STYLOMETRY_AI,
    SignalName.STYLOMETRY_DECEPTION,
    SignalName.CONTEXTUAL_AI,
    SignalName.CONTEXTUAL_DECEPTION,
    SignalName.IMAGE_TAMPER,
}


class SanitizedInput(Strict):
    request_id: str
    input_type: InputType
    text: str | None = None
    image_bytes: bytes | None = Field(default=None, exclude=True, repr=False)
    image_format: Literal["jpeg", "png", "webp"] | None = None
    source_url: str | None = None
    warnings: tuple[str, ...] = ()


class TextMark(Strict):
    start: int = Field(ge=0)
    end: int
    score: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def validate_offsets(self) -> TextMark:
        if self.end <= self.start:
            raise ValueError("TextMark.end must be greater than start")
        return self


class Hotspot(Strict):
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    width: float = Field(gt=0, le=1)
    height: float = Field(gt=0, le=1)
    score: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def validate_bounds(self) -> Hotspot:
        if self.x + self.width > 1.0000001 or self.y + self.height > 1.0000001:
            raise ValueError("Hotspot must fit within normalized image bounds")
        return self


class Source(Strict):
    claim: str
    title: str
    url: str
    snippet: str
    retrieved_at: datetime
    similarity: float
    domain_rating: Literal["trusted", "untrusted", "unlisted"]
    simulated: bool

    @field_validator("similarity")
    @classmethod
    def finite_similarity(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("similarity must be finite")
        return value


class Attribution(Strict):
    chatgpt: float = Field(ge=0, le=1)
    claude: float = Field(ge=0, le=1)
    gemini: float = Field(ge=0, le=1)
    human: float = Field(ge=0, le=1)
    unknown: float = Field(ge=0, le=1)
    experimental: Literal[True] = True

    @model_validator(mode="after")
    def probabilities_sum_to_one(self) -> Attribution:
        total = self.chatgpt + self.claude + self.gemini + self.human + self.unknown
        if abs(total - 1.0) > 0.001:
            raise ValueError("Attribution probabilities must sum to 1 within 0.001")
        return self


class ModuleResult(Strict):
    module: ModuleName
    status: ModuleStatus
    version: str
    is_stub: bool
    latency_ms: float = Field(default=0, ge=0)
    signals: dict[SignalName, float] = Field(default_factory=dict)
    text_marks: tuple[TextMark, ...] = ()
    hotspots: tuple[Hotspot, ...] = ()
    sources: tuple[Source, ...] = ()
    attribution: Attribution | None = None
    warnings: tuple[str, ...] = ()
    detail: str | None = None

    @field_validator("signals")
    @classmethod
    def validate_signal_domains(cls, signals: dict[SignalName, float]) -> dict[SignalName, float]:
        for name, value in signals.items():
            if not math.isfinite(value):
                raise ValueError(f"Signal {name.value} must be finite")
            if name in PROBABILITY_SIGNALS and not 0 <= value <= 1:
                raise ValueError(f"Signal {name.value} must be between 0 and 1")
            if name == SignalName.SCAM_INDICATOR_COUNT and value < 0:
                raise ValueError("scam_indicator_count must be non-negative")
            if name == SignalName.MEAN_TOKEN_LOGPROB and value > 0:
                raise ValueError("mean_token_logprob must be 0 or less")
            if name == SignalName.CLIP_SIMILARITY and not -1 <= value <= 1:
                raise ValueError("clip_similarity must be between -1 and 1")
        return signals


class Explanation(Strict):
    summary: str
    reasons: tuple[str, ...]
    next_steps: tuple[str, ...]
    limitations: tuple[str, ...]


class AnalysisResult(Strict):
    contract_version: str = CONTRACT_VERSION
    request_id: str
    created_at: datetime
    input_type: InputType
    sanitized_text: str | None
    verdict: Verdict
    abstain_reason: str | None
    risk_score: float | None = Field(ge=0, le=1)
    ai_likelihood: float | None = Field(default=None, ge=0, le=1)
    attribution: Attribution | None
    modules: tuple[ModuleResult, ...]
    text_marks: tuple[TextMark, ...]
    hotspots: tuple[Hotspot, ...]
    sources: tuple[Source, ...]
    explanation: Explanation
    warnings: tuple[str, ...]
    is_simulated: bool

    @model_validator(mode="after")
    def validate_result_invariants(self) -> AnalysisResult:
        is_abstain = self.verdict == Verdict.ABSTAIN
        if is_abstain != (self.abstain_reason is not None):
            raise ValueError("abstain_reason must be set if and only if verdict is abstain")
        if is_abstain and self.risk_score is not None:
            raise ValueError("risk_score must be null when verdict is abstain")
        if self.sanitized_text is not None:
            text_length = len(self.sanitized_text)
            for mark in self.text_marks:
                if mark.end > text_length:
                    raise ValueError("TextMark offsets must fit sanitized_text code points")
        if any(module.is_stub and module.status == ModuleStatus.OK for module in self.modules):
            if not self.is_simulated:
                raise ValueError("is_simulated must be true when a stub module contributes")
        return self


class AnalysisModule(Protocol):
    name: ModuleName
    version: str
    is_stub: bool

    def skip_reason(self, item: SanitizedInput) -> str | None: ...

    def run(self, item: SanitizedInput) -> ModuleResult: ...
