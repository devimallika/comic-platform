"""Async SQLAlchemy 2.0 database engine and session factory."""
from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""


def _make_engine(url: str):
    kwargs: dict = {"echo": False, "future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_pre_ping"] = True
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10
        kwargs["connect_args"] = {"timeout": 8}
    return create_async_engine(url, **kwargs)


engine = _make_engine(settings.async_database_url)
active_database_mode: str = "sqlite" if settings.is_sqlite else "postgres"

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async SQLAlchemy session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Create database tables if they do not exist, with SQLite fallback if Postgres is unreachable."""
    global engine, AsyncSessionLocal, active_database_mode
    import models  # noqa: F401

    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        return
    except Exception as exc:
        if settings.is_sqlite:
            raise
        logger.warning(
            "PostgreSQL connection failed (%s: %s). Falling back to local SQLite "
            "(sqlite+aiosqlite:///./comic_platform.db). Use a Supabase IPv4 pooler URL "
            "in DATABASE_URL for remote Postgres.",
            type(exc).__name__,
            exc,
        )
        fallback_url = "sqlite+aiosqlite:///./comic_platform.db"
        engine = _make_engine(fallback_url)
        AsyncSessionLocal = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
        active_database_mode = "sqlite-fallback"
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
