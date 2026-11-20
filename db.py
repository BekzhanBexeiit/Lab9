"""Дерекқор сессиясы — SQLAlchemy engine және get_db dependency."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import settings

# Engine — дерекқормен бір қосылым пулы
engine = create_engine(settings.database_url, echo=settings.sql_echo)

# Session фабрикасы
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI Depends-пен пайдаланылатын сессия генераторы.

    Request басталғанда сессия ашылады, аяқталғанда жабылады.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
