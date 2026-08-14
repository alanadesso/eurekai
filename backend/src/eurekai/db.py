import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from eurekai.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def _make_engine():
    url = settings.database_url
    if not url:
        logger.warning(
            "DATABASE_URL is unset — falling back to SQLite (eurekai.db). "
            "Acceptable only for throwaway use; set DATABASE_URL for Postgres."
        )
        url = "sqlite:///eurekai.db"
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, future=True, connect_args=connect_args)


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)
