"""Async SQLAlchemy 2.0 database engine, session management, and declarative base."""

from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def create_engine_and_sessionmaker(
    database_url: str,
) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    """Build an async SQLAlchemy engine and session factory."""
    connect_args: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    engine = create_async_engine(
        database_url,
        echo=False,
        pool_pre_ping=not database_url.startswith("sqlite"),
        connect_args=connect_args,
    )
    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    return engine, session_factory


_settings = get_settings()
engine, async_session_factory = create_engine_and_sessionmaker(_settings.database_url)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield a scoped async database session per request."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_db_health(session: AsyncSession) -> bool:
    """Verify live database connectivity with a lightweight query."""
    try:
        await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
