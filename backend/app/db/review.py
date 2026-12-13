from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from backend.app.db.models import ReviewItem
from backend.app.gateway import pii


def review_retention_days() -> int:
    """Return configured review retention; default is seven days."""
    raw_value = os.getenv("INVESTIGAZE_REVIEW_RETENTION_DAYS", "7")
    try:
        days = int(raw_value)
    except ValueError as exc:
        raise ValueError("INVESTIGAZE_REVIEW_RETENTION_DAYS must be an integer.") from exc
    if days < 1:
        raise ValueError("Review retention must be at least one day.")
    return days


def add_review_item(db: Session, submission_id: int, sanitized_text: str) -> ReviewItem:
    """Persist scrubbed text only after the PII gateway has a real implementation."""
    if pii.IS_STUB:
        raise PermissionError("Review storage is disabled while PII scrubbing is a stub.")
    item = ReviewItem(
        submission_id=submission_id,
        sanitized_text=sanitized_text,
        expires_at=datetime.now(timezone.utc) + timedelta(days=review_retention_days()),
    )
    db.add(item)
    return item
