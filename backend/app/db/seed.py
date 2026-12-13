from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import User

DEV_USER_EMAIL = "dev-user@investigaze.local"


def seed_dev_user(db: Session) -> User:
    user = db.scalar(select(User).where(User.email == DEV_USER_EMAIL))
    if user is None:
        user = User(email=DEV_USER_EMAIL, role="user")
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
