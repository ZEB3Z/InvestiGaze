from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.contracts import (
    AnalysisResult,
    Attribution,
    Hotspot,
    ModuleResult,
    TextMark,
)

FIXTURES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "fixtures"


def test_strict_contract_rejects_extra_fields():
    with pytest.raises(ValidationError):
        TextMark(start=0, end=1, score=0.5, surprise="not allowed")


def test_contract_rejects_out_of_range_values():
    with pytest.raises(ValidationError):
        TextMark(start=0, end=1, score=1.1)
    with pytest.raises(ValidationError):
        Hotspot(x=0.0, y=0.0, width=1.1, height=0.2, score=0.5)
    with pytest.raises(ValidationError):
        ModuleResult(
            module="lexical", status="ok", version="x", is_stub=False,
            signals={"lexical_deception": 1.5},
        )


def test_text_mark_offsets_must_be_valid():
    with pytest.raises(ValidationError):
        TextMark(start=2, end=2, score=0.2)


def test_attribution_must_sum_to_one():
    with pytest.raises(ValidationError):
        Attribution(chatgpt=0.2, claude=0.2, gemini=0.2, human=0.2, unknown=0.3)


def test_fixture_files_validate_against_analysis_result():
    fixture_files = sorted(FIXTURES.glob("*.json"))
    assert len(fixture_files) == 5
    for fixture_path in fixture_files:
        AnalysisResult.model_validate(json.loads(fixture_path.read_text(encoding="utf-8")))


def test_analysis_result_enforces_abstention_invariants():
    data = json.loads((FIXTURES / "abstain-result.json").read_text(encoding="utf-8"))
    data["abstain_reason"] = None
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(data)


def test_analysis_result_rejects_marks_past_sanitized_text():
    data = json.loads((FIXTURES / "full-text-result.json").read_text(encoding="utf-8"))
    data["text_marks"] = [{"start": 0, "end": len(data["sanitized_text"]) + 1, "score": 0.5}]
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(data)
