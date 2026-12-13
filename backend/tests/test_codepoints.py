from __future__ import annotations

import json
from pathlib import Path

from backend.app.contracts import AnalysisResult, TextMark


def test_contract_offsets_count_unicode_code_points():
    text = 'A😀B'
    mark = TextMark(start=1, end=2, score=0.5)
    assert list(text)[mark.start:mark.end] == ['😀']
    fixture = Path(__file__).resolve().parents[2] / 'frontend' / 'src' / 'fixtures' / 'emoji-text-result.json'
    result = AnalysisResult.model_validate(json.loads(fixture.read_text(encoding='utf-8')))
    assert result.sanitized_text and '😀' in result.sanitized_text
