from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from backend.app.contracts import ModuleResult, SignalName, Verdict

DEFAULT_RULES_PATH = Path(__file__).resolve().parents[1] / "config" / "rules.yaml"


@dataclass(frozen=True)
class RuleConfig:
    t_low: float = 0.35
    t_high: float = 0.70
    signal_fire: float = 0.50
    scam_count_fire: int = 1
    min_text_chars: int = 50

    @classmethod
    def load(cls, path: Path = DEFAULT_RULES_PATH) -> RuleConfig:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return cls(**raw)


@dataclass(frozen=True)
class VerdictDecision:
    verdict: Verdict
    abstain_reason: str | None
    risk_families_firing: tuple[str, ...]


def source_rule_hook(verdict: Verdict, sources: tuple[object, ...]) -> Verdict:
    """Reserved hook. Source evidence has no effect in this foundation."""
    del sources
    return verdict


def _risk_families(
    modules: tuple[ModuleResult, ...], config: RuleConfig
) -> tuple[str, ...]:
    values: dict[SignalName, list[float]] = {}
    for module in modules:
        if module.status.value != "ok":
            continue
        for signal, value in module.signals.items():
            values.setdefault(signal, []).append(value)

    checks = (
        (SignalName.LEXICAL_DECEPTION, "lexical_deception", config.signal_fire),
        (SignalName.CONTEXTUAL_DECEPTION, "contextual_deception", config.signal_fire),
        (SignalName.STYLOMETRY_DECEPTION, "stylometry_deception", config.signal_fire),
        (SignalName.SCAM_INDICATOR_COUNT, "scam_indicator_count", config.scam_count_fire),
        (SignalName.IMAGE_TAMPER, "image_tamper", config.signal_fire),
    )
    return tuple(
        family
        for signal, family, threshold in checks
        if any(value >= threshold for value in values.get(signal, []))
    )


def evaluate_verdict(
    *,
    risk_score: float | None,
    modules: tuple[ModuleResult, ...],
    text: str | None,
    has_image_signal: bool,
    language_supported: bool | None,
    config: RuleConfig | None = None,
    sources: tuple[object, ...] = (),
) -> VerdictDecision:
    config = config or RuleConfig.load()
    families = _risk_families(modules, config)
    if language_supported is False:
        return VerdictDecision(Verdict.ABSTAIN, "Unsupported language.", families)
    if risk_score is None:
        return VerdictDecision(Verdict.ABSTAIN, "No risk signal is available.", families)
    if len(text or "") < config.min_text_chars and not has_image_signal:
        return VerdictDecision(Verdict.ABSTAIN, "Text is below the minimum length and no image signal is available.", families)

    if risk_score >= config.t_high and len(families) >= 2:
        verdict = Verdict.LIKELY_DECEPTIVE
    elif risk_score < config.t_low:
        verdict = Verdict.LIKELY_AUTHENTIC
    else:
        verdict = Verdict.NEEDS_VERIFICATION
    verdict = source_rule_hook(verdict, sources)
    return VerdictDecision(verdict, None, families)
