"""Shared offline test fixtures using in-memory SQLite async engine."""

from collections.abc import AsyncGenerator
from pathlib import Path

import app.modules.applications.models  # noqa: F401
import app.modules.ats.models  # noqa: F401
import app.modules.auth.models  # noqa: F401
import app.modules.coding.models  # noqa: F401
import app.modules.github.models  # noqa: F401
import app.modules.interviews.models  # noqa: F401
import app.modules.jobs.models  # noqa: F401
import app.modules.profile.models  # noqa: F401
import app.modules.resume.models  # noqa: F401
import app.modules.roadmap.models  # noqa: F401
import app.modules.skills.models  # noqa: F401
import pytest
from app.core.config import Settings, get_settings
from app.core.db import Base, create_engine_and_sessionmaker, get_db_session
from app.main import create_app
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Provide isolated test settings without live external keys."""
    return Settings(
        app_env="test",
        database_url="sqlite+aiosqlite:///:memory:",
        secret_key="test-only-secret-key-for-careerpilot-ai-unit-suite",
        upload_storage_dir=str(tmp_path / "uploads"),
        max_resume_upload_bytes=1024 * 1024,
        gemini_api_key="",
        cookie_secure=False,
    )


@pytest.fixture
async def client(test_settings: Settings) -> AsyncGenerator[AsyncClient, None]:
    """Provide an AsyncClient wired to a fresh in-memory database per test."""
    engine, session_factory = create_engine_and_sessionmaker(test_settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    app = create_app(test_settings)

    async def override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    await engine.dispose()
