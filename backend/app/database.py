"""Database engine, session management, and pgvector extension initialization."""

from __future__ import annotations

import logging
import os
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class Base(DeclarativeBase):
    """SQLAlchemy 2.0 declarative base."""


def resolve_effective_db_url(db_url: str | None = None) -> str:
    url = db_url or settings.DATABASE_URL
    if (os.getenv("VERCEL") or os.getenv("VERCEL_SERVERLESS")) and (
        "localhost" in url or "127.0.0.1" in url
    ):
        return "sqlite:////tmp/insightpulse_vercel.db"
    return url


def create_db_engine(db_url: str | None = None):
    url = resolve_effective_db_url(db_url)
    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            future=True,
        )
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        future=True,
    )


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_pgvector_extension(target_engine=None) -> bool:
    """Enable pgvector extension on PostgreSQL databases if available."""
    eng = target_engine or engine
    if eng.dialect.name != "postgresql":
        return False
    try:
        with eng.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        return True
    except Exception as exc:
        logger.warning("Could not enable pgvector extension: %s", exc)
        return False


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a transactional database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
