from __future__ import annotations

import pytest

from backend.app.db.review import review_retention_days
from backend.app.db.review import add_review_item
from backend.app.gateway import pii


def test_review_retention_defaults_to_seven_days(monkeypatch):
    monkeypatch.delenv('INVESTIGAZE_REVIEW_RETENTION_DAYS', raising=False)
    assert review_retention_days() == 7


def test_review_retention_is_configurable(monkeypatch):
    monkeypatch.setenv('INVESTIGAZE_REVIEW_RETENTION_DAYS', '14')
    assert review_retention_days() == 14


def test_review_retention_rejects_non_positive_or_invalid_values(monkeypatch):
    monkeypatch.setenv('INVESTIGAZE_REVIEW_RETENTION_DAYS', '0')
    with pytest.raises(ValueError):
        review_retention_days()
    monkeypatch.setenv('INVESTIGAZE_REVIEW_RETENTION_DAYS', 'seven')
    with pytest.raises(ValueError):
        review_retention_days()


def test_review_write_is_blocked_while_pii_is_stub(monkeypatch):
    monkeypatch.setattr(pii, 'IS_STUB', True)
    with pytest.raises(PermissionError):
        add_review_item(None, submission_id=1, sanitized_text='must not persist')
