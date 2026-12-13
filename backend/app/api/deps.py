from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db.models import User
from backend.app.db.seed import seed_dev_user


def get_current_user(db: Session = Depends(get_db)) -> User:
    """Temporary development identity; replace before exposing the application."""
    return seed_dev_user(db)


def db_session(db: Session = Depends(get_db)) -> Generator[Session, None, None]:
    yield db
