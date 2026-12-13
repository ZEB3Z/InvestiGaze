from dataclasses import dataclass
from typing import Protocol

from backend.app.contracts import ModuleResult, SignalName

DECEPTION_SIGNALS = (
    SignalName.LEXICAL_DECEPTION,
    SignalName.CONTEXTUAL_DECEPTION,
    SignalName.STYLOMETRY_DECEPTION,
    SignalName.IMAGE_TAMPER,
)
AI_SIGNALS = (SignalName.STYLOMETRY_AI, SignalName.CONTEXTUAL_AI)


@dataclass(frozen=True)
class FusionOutput:
    risk_score: float | None
    ai_likelihood: float | None


class Fuser(Protocol):
    name: str
    version: str
    is_stub: bool

    def fuse(self, modules: tuple[ModuleResult, ...]) -> FusionOutput: ...


class MeanStubFuser:
    name = "mean_stub_fuser"
    version = "0.1.0"
    is_stub = True

    def fuse(self, modules: tuple[ModuleResult, ...]) -> FusionOutput:
        risk_values = [
            result.signals[signal]
            for result in modules
            for signal in DECEPTION_SIGNALS
            if result.status.value == "ok" and signal in result.signals
        ]
        ai_values = [
            result.signals[signal]
            for result in modules
            for signal in AI_SIGNALS
            if result.status.value == "ok" and signal in result.signals
        ]
        return FusionOutput(
            risk_score=sum(risk_values) / len(risk_values) if risk_values else None,
            ai_likelihood=sum(ai_values) / len(ai_values) if ai_values else None,
        )
