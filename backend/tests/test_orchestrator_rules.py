from __future__ import annotations

from backend.app.contracts import (
    InputType,
    ModuleName,
    ModuleResult,
    ModuleStatus,
    SanitizedInput,
    SignalName,
    Verdict,
)
from backend.app.modules.fusion import MeanStubFuser
from backend.app.orchestrator import Orchestrator
from backend.app.registry import ModuleRegistry
from backend.app.rules import RuleConfig, evaluate_verdict


class RaisingModule:
    name = ModuleName.LEXICAL
    version = "test"
    is_stub = False

    def skip_reason(self, item):
        del item
        return None

    def run(self, item):
        del item
        raise RuntimeError("sensitive input should not leak")


class TinyRegistry:
    def __init__(self, modules):
        self.modules = modules

    def all(self):
        return tuple(self.modules)


def test_module_exception_is_isolated():
    item = SanitizedInput(request_id="r", input_type=InputType.TEXT, text="x" * 80)
    output = Orchestrator(TinyRegistry([RaisingModule()]), MeanStubFuser()).run(item)
    assert len(output.modules) == 1
    assert output.modules[0].status == ModuleStatus.ERROR
    assert output.modules[0].detail == "RuntimeError"
    assert "sensitive input" not in str(output.modules[0].model_dump())


def test_image_only_input_skips_text_modules():
    item = SanitizedInput(
        request_id="image", input_type=InputType.IMAGE,
        image_bytes=b"\x89PNG\r\n\x1a\n", image_format="png",
    )
    results = Orchestrator().run(item).modules
    text_names = {ModuleName.LEXICAL, ModuleName.STYLOMETRY, ModuleName.CONTEXTUAL, ModuleName.WORD_MARKS, ModuleName.ATTRIBUTION}
    statuses = {result.module: result.status for result in results}
    assert all(statuses[name] == ModuleStatus.SKIPPED for name in text_names)
    assert statuses[ModuleName.IMAGE_FORENSICS] == ModuleStatus.SKIPPED


def module(module_name, **signals):
    return ModuleResult(
        module=module_name, status=ModuleStatus.OK, version="test", is_stub=False,
        signals={SignalName(key): value for key, value in signals.items()},
    )


CFG = RuleConfig(t_low=0.35, t_high=0.70, signal_fire=0.50, scam_count_fire=1, min_text_chars=50)
LONG_TEXT = "An ordinary sufficiently long sample claim for the decision rules." 


def decide(risk, modules, text=LONG_TEXT, image=False):
    return evaluate_verdict(
        risk_score=risk, modules=tuple(modules), text=text,
        has_image_signal=image, language_supported=True, config=CFG,
    ).verdict


def test_ai_signals_alone_never_create_deceptive_verdict():
    result = module(ModuleName.STYLOMETRY, stylometry_ai=1.0)
    assert decide(0.99, [result]) == Verdict.NEEDS_VERIFICATION


def test_one_risk_family_never_creates_deceptive_verdict():
    result = module(ModuleName.LEXICAL, lexical_deception=0.99)
    assert decide(0.99, [result]) == Verdict.NEEDS_VERIFICATION


def test_two_risk_families_can_create_deceptive_verdict():
    results = [
        module(ModuleName.LEXICAL, lexical_deception=0.9),
        module(ModuleName.CONTEXTUAL, contextual_deception=0.8),
    ]
    assert decide(0.8, results) == Verdict.LIKELY_DECEPTIVE


def test_short_text_abstains_without_image_signal():
    result = module(ModuleName.LEXICAL, lexical_deception=0.1)
    decision = evaluate_verdict(
        risk_score=0.1, modules=(result,), text="short", has_image_signal=False,
        language_supported=True, config=CFG,
    )
    assert decision.verdict == Verdict.ABSTAIN
    assert decision.abstain_reason


def test_language_unsupported_abstains():
    result = module(ModuleName.LEXICAL, lexical_deception=0.1)
    decision = evaluate_verdict(
        risk_score=0.1, modules=(result,), text=LONG_TEXT, has_image_signal=False,
        language_supported=False, config=CFG,
    )
    assert decision.verdict == Verdict.ABSTAIN


def test_registry_has_all_declared_modules():
    assert len(ModuleRegistry().all()) == len(ModuleName)


def test_pipeline_preserves_unsupported_language_for_verdict_rule(monkeypatch):
    from backend.app.gateway import pipeline
    from backend.app.gateway.types import LanguageCheck
    from backend.app.api.routes import _analyse

    monkeypatch.setattr(
        pipeline.language,
        'detect_language',
        lambda text: LanguageCheck(
            supported=False,
            language='fil',
            warnings=('Language is not supported by this analysis configuration.',),
        ),
    )
    item = pipeline.prepare_text('A sufficiently long example claim that should be marked unsupported.')
    result = _analyse(item)
    assert result.verdict == Verdict.ABSTAIN
    assert result.abstain_reason == 'Unsupported language.'
