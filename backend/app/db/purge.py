from datetime import datetime, timezone

from sqlalchemy import delete

from backend.app.db.database import SessionLocal
from backend.app.db.models import ReviewItem


def purge_expired_review_items() -> int:
    with SessionLocal() as db:
        result = db.execute(
            delete(ReviewItem).where(ReviewItem.expires_at <= datetime.now(timezone.utc))
        )
        db.commit()
        return int(result.rowcount or 0)


if __name__ == "__main__":
    print(f"Purged {purge_expired_review_items()} expired review item(s).")
