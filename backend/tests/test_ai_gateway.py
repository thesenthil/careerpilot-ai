"""Offline tests for AIGateway: consent, missing keys, retries, quotas, rate limits, and Ollama."""

import json
import uuid

import pytest
from app.ai.gateway import (
    AIGateway,
    OpenAICompatibleProvider,
    ProviderQuotaError,
    ProviderRawResponse,
    ProviderTransientError,
)
from app.ai.rate_limiter import AIRateLimiter
from app.ai.schemas import ResumeSummarySuggestionAI
from app.core.config import Settings
from app.core.db import create_engine_and_sessionmaker
from app.core.exceptions import ForbiddenError, RateLimitError, ServiceUnavailableError
from app.modules.auth.models import AuditLog, User
from app.modules.auth.repository import AuthRepository
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class _FakeProvider:
    is_external = True

    def __init__(self, outcomes: list[ProviderRawResponse | Exception]) -> None:
        self._outcomes = list(outcomes)
        self.calls = 0

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: str,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        self.calls += 1
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


async def _create_test_user(session: AsyncSession, email: str) -> User:
    repo = AuthRepository(session)
    return await repo.create_user(
        email=email,
        password_hash="hashed",
        full_name="AI Tester",
        persona="developer",
        preferred_language="en",
    )


async def test_ai_status_endpoint_never_exposes_api_key(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "aistatus@example.com", "password": "StrongPassword123!", "full_name": "AI"},
    )
    token = reg.json()["access_token"]
    res = await client.get("/api/v1/ai/status", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "gemini"
    assert body["fast_model"] == "gemini-3.5-flash-lite"
    assert body["reasoning_model"] == "gemini-3.8-flash"
    assert body["configured"] is False
    assert body["ai_consent_granted"] is True


async def test_gateway_missing_key_raises_service_unavailable(test_settings: Settings) -> None:
    engine, factory = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
    from app.core.db import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with factory() as session:
        user = await _create_test_user(session, "nokey@example.com")
        gw = AIGateway(test_settings)
        with pytest.raises(ServiceUnavailableError, match="GEMINI_API_KEY"):
            await gw.generate_structured(
                session=session,
                user_id=user.id,
                action="summary",
                system_prompt="sys",
                user_prompt="usr",
                response_schema=ResumeSummarySuggestionAI,
            )
    await engine.dispose()


async def test_gateway_requires_explicit_ai_consent(test_settings: Settings) -> None:
    engine, factory = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
    from app.core.db import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with factory() as session:
        user = await _create_test_user(session, "noconsent@example.com")
        await AuthRepository(session).upsert_consent(
            user_id=user.id, consent_type="ai_processing", granted=False
        )
        fake = _FakeProvider([])
        gw = AIGateway(
            test_settings,
            provider=fake,
            rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=10),
        )
        with pytest.raises(ForbiddenError, match="consent"):
            await gw.generate_structured(
                session=session,
                user_id=user.id,
                action="summary",
                system_prompt="sys",
                user_prompt="usr",
                response_schema=ResumeSummarySuggestionAI,
            )
        assert fake.calls == 0
    await engine.dispose()


async def test_gateway_retries_strips_fences_tracks_tokens_and_handles_quota(
    test_settings: Settings,
) -> None:
    engine, factory = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
    from app.core.db import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    valid_json = json.dumps(
        {
            "suggested_summary": "Backend engineer experienced with Python and PostgreSQL.",
            "used_evidence_facts": ["Python", "PostgreSQL"],
            "notes": "",
        }
    )

    async with factory() as session:
        user = await _create_test_user(session, "retry@example.com")
        fake = _FakeProvider(
            [
                ProviderTransientError("timeout"),
                ProviderRawResponse(
                    text=f"```json\n{valid_json}\n```",
                    model="gemini-3.5-flash-lite",
                    provider="gemini",
                    prompt_tokens=120,
                    completion_tokens=45,
                    total_tokens=165,
                ),
            ]
        )
        gw = AIGateway(
            test_settings,
            provider=fake,
            rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=2),
        )
        res = await gw.generate_structured(
            session=session,
            user_id=user.id,
            action="summary_test",
            system_prompt="sys",
            user_prompt="usr",
            response_schema=ResumeSummarySuggestionAI,
        )
        assert fake.calls == 2
        assert res.usage.total_tokens == 165
        assert "Backend engineer" in res.data.suggested_summary

        # Verify PII-safe token audit record
        audit = await session.scalar(select(AuditLog).where(AuditLog.user_id == user.id))
        assert audit is not None
        assert audit.action == "ai.summary_test"
        assert audit.metadata_json["total_tokens"] == 165

        # Quota exhaustion surfaces clean 429 RateLimitError
        quota_gw = AIGateway(
            test_settings,
            provider=_FakeProvider([ProviderQuotaError("Quota exhausted")]),
            rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=5),
        )
        with pytest.raises(RateLimitError, match="Quota exhausted"):
            await quota_gw.generate_structured(
                session=session,
                user_id=user.id,
                action="summary_test",
                system_prompt="sys",
                user_prompt="usr",
                response_schema=ResumeSummarySuggestionAI,
            )

        # Rate limiter blocks beyond max_per_minute
        rl = AIRateLimiter(redis_url="memory://", max_per_minute=1)
        await rl.check_and_consume(uuid.uuid4() if False else user.id)
        with pytest.raises(RateLimitError):
            await rl.check_and_consume(user.id)

    await engine.dispose()


def test_local_ollama_provider_marked_non_external(test_settings: Settings) -> None:
    local_settings = test_settings.model_copy(update={"ai_provider": "local"})
    provider = OpenAICompatibleProvider(local_settings, is_local=True)
    assert provider.is_external is False
    status = AIGateway(local_settings).status()
    assert status.provider == "local"
    assert status.fast_model == local_settings.local_llm_model
