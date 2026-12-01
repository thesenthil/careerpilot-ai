"""Guardrail tests: invalid model, secret redaction, malformed JSON, Truth-Guard, fallback."""

from __future__ import annotations

import json
import uuid
from typing import Any
from unittest.mock import patch

import pymupdf
import pytest
from app.ai.gateway import (
    AIGateway,
    GeminiProvider,
    ProviderRawResponse,
    redact_secrets,
)
from app.ai.rate_limiter import AIRateLimiter
from app.ai.schemas import ResumeSummarySuggestionAI
from app.api.v1.resumes import get_ai_gateway as get_resumes_gateway
from app.api.v1.uploads import get_ai_gateway as get_uploads_gateway
from app.core.config import Settings
from app.core.db import Base, create_engine_and_sessionmaker
from app.core.exceptions import ServiceUnavailableError
from app.modules.auth.repository import AuthRepository
from google.genai.errors import APIError as GenAIAPIError
from httpx import AsyncClient
from pydantic import BaseModel


class _FakeSequenceProvider:
    is_external = True

    def __init__(self, responses: list[ProviderRawResponse | Exception]) -> None:
        self._responses = list(responses)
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
        del system_prompt, user_prompt, schema, tier, timeout_seconds
        self.calls += 1
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class _HallucinatingLLM:
    """Simulates an unruly LLM trying to invent skills, metrics, and employers."""

    is_external = True

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: str,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        del system_prompt, user_prompt, tier, timeout_seconds
        name = schema.__name__
        if name in ("ParsedResumeAI", "ParsedResumeDraft"):
            payload: dict[str, Any] = {
                "contact": {"email": "casey@example.com"},
                "summary": "Python developer.",
                "skills": [
                    {"name": "Python", "skill_type": "technical", "category": "Backend"},
                    {
                        "name": "FakeQuantumDB",
                        "skill_type": "technical",
                        "category": "Hallucinated",
                    },
                ],
                "experiences": [
                    {"role": "Intern", "company": "SynthCloud", "bullets_md": "- Built APIs"},
                    {"role": "CEO", "company": "ImaginaryCorp", "bullets_md": "- Led IPO"},
                ],
                "projects": [],
                "educations": [],
            }
        elif name == "ResumeSummarySuggestionAI":
            payload = {
                "suggested_summary": "Python engineer driving 99% latency drop.",
                "used_evidence_facts": ["Python", "HallucinatedSkill"],
                "notes": "Drafted.",
            }
        elif name == "BulletImprovementBatchAI":
            payload = {
                "improvements": [
                    {
                        "original_bullet": "Built REST APIs in FastAPI",
                        "improved_bullet": "Engineered FastAPI REST APIs boosting speed by 75%",
                        "action_verbs_suggested": ["Engineered"],
                        "grammar_notes": "Stronger verb.",
                        "requires_metric_confirmation": False,
                    }
                ]
            }
        else:
            payload = {
                "tailored_summary": "Python developer tailored summary.",
                "bullet_rewrites": [],
                "emphasized_existing_skills": ["Python", "Kubernetes"],
                "missing_jd_skills_gap_warning": ["Terraform"],
            }
        return ProviderRawResponse(
            text=json.dumps(payload),
            model="gemini-3.5-flash-lite",
            provider="gemini",
            prompt_tokens=60,
            completion_tokens=40,
            total_tokens=100,
        )


def _sample_pdf(text: str) -> bytes:
    doc = pymupdf.open()  # type: ignore[no-untyped-call]
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)  # type: ignore[no-untyped-call]
    raw = bytes(doc.tobytes())
    doc.close()
    return raw


def test_secret_redaction_never_leaks_api_keys() -> None:
    msg = (
        "Error at https://api.example.com?key=AIzaSyDummySecretValue1234567890abcd "
        "and sk-1234567890abcdef"
    )
    redacted = redact_secrets(msg)
    assert "AIzaSyDummy" not in redacted
    assert "sk-123456" not in redacted
    assert "[REDACTED_KEY]" in redacted


async def test_gemini_invalid_model_and_invalid_key_errors(test_settings: Settings) -> None:
    bad_model_settings = test_settings.model_copy(
        update={
            "gemini_api_key": "AIzaSyTestDummyKeyForOfflineUnitSuiteOnly12345",
            "gemini_model_fast": "gemini-invalid-99",
        }
    )
    provider = GeminiProvider(bad_model_settings)

    def _raise_404(*args: Any, **kwargs: Any) -> Any:
        del args, kwargs
        raise GenAIAPIError(404, {"error": {"message": "models/gemini-invalid-99 is not found"}})

    with patch.object(provider._client.models, "generate_content", side_effect=_raise_404):
        with pytest.raises(ServiceUnavailableError, match="invalid or unsupported"):
            await provider.generate_json(
                system_prompt="sys",
                user_prompt="usr",
                schema=ResumeSummarySuggestionAI,
                tier="fast",
                timeout_seconds=5.0,
            )

    def _raise_403(*args: Any, **kwargs: Any) -> Any:
        del args, kwargs
        raise GenAIAPIError(403, {"error": {"message": "API_KEY_INVALID: bad key"}})

    with patch.object(provider._client.models, "generate_content", side_effect=_raise_403):
        with pytest.raises(ServiceUnavailableError, match="invalid or unauthorized"):
            await provider.generate_json(
                system_prompt="sys",
                user_prompt="usr",
                schema=ResumeSummarySuggestionAI,
                tier="fast",
                timeout_seconds=5.0,
            )


async def test_malformed_json_retries_then_raises_service_unavailable(
    test_settings: Settings,
) -> None:
    engine, factory = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with factory() as session:
        user = await AuthRepository(session).create_user(
            email="malformed@example.com",
            password_hash="hash",
            full_name="Schema Tester",
            persona="developer",
            preferred_language="en",
        )
        fake = _FakeSequenceProvider(
            [
                ProviderRawResponse(text="not json", model="m", provider="gemini"),
                ProviderRawResponse(text='{"wrong_field": 1}', model="m", provider="gemini"),
                ProviderRawResponse(text="still broken", model="m", provider="gemini"),
            ]
        )
        gw = AIGateway(
            test_settings.model_copy(update={"ai_max_retries": 2}),
            provider=fake,
            rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=20),
        )
        with pytest.raises(ServiceUnavailableError, match="failed after 3 attempts"):
            await gw.generate_structured(
                session=session,
                user_id=user.id,
                action="schema_check",
                system_prompt="sys",
                user_prompt="usr",
                response_schema=ResumeSummarySuggestionAI,
            )
        assert fake.calls == 3

    await engine.dispose()


async def test_truth_guard_across_upload_parse_summary_bullets_and_tailor(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    transport_app = client._transport.app  # type: ignore[attr-defined]
    fake_gw = AIGateway(
        test_settings,
        provider=_HallucinatingLLM(),
        rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=20),
    )
    transport_app.dependency_overrides[get_uploads_gateway] = lambda: fake_gw
    transport_app.dependency_overrides[get_resumes_gateway] = lambda: fake_gw

    try:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": f"tg-{uuid.uuid4().hex[:6]}@example.com",
                "password": "StrongPassword123!",
                "full_name": "Casey Truth",
            },
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Upload & AI-parse filters out hallucinated skills & employers
        pdf = _sample_pdf(
            "Casey Truth\ncasey@example.com\nSKILLS\nPython\nEXPERIENCE\nIntern at SynthCloud"
        )
        up = await client.post(
            "/api/v1/uploads",
            headers=headers,
            files={"file": ("casey.pdf", pdf, "application/pdf")},
        )
        upload_id = up.json()["id"]

        ai_parsed = await client.post(f"/api/v1/uploads/{upload_id}/ai-parse", headers=headers)
        assert ai_parsed.status_code == 200
        draft = ai_parsed.json()["parsed_draft_json"]
        skills = [s["name"] for s in draft["skills"]]
        companies = [e["company"] for e in draft["experiences"]]
        assert "Python" in skills
        assert "FakeQuantumDB" not in skills
        assert "SynthCloud" in companies
        assert "ImaginaryCorp" not in companies

        # 2. Resume summary/bullets/tailor Truth-Guard checks
        created = await client.post(
            "/api/v1/resumes",
            headers=headers,
            json={"title": "Truth Resume", "template_id": "technical_dev", "source_mode": "blank"},
        )
        rid = created.json()["id"]
        content = created.json()["content_json"]
        content["technical_skills"] = ["Python", "FastAPI"]
        content["experiences"] = [
            {"role": "Intern", "company": "SynthCloud", "bullets": ["Built REST APIs in FastAPI"]}
        ]
        await client.patch(
            f"/api/v1/resumes/{rid}", headers=headers, json={"content_json": content}
        )

        sum_res = await client.post(
            f"/api/v1/resumes/{rid}/ai/summary",
            headers=headers,
            json={"target_role": "Backend Engineer"},
        )
        assert "HallucinatedSkill" not in sum_res.json()["data"]["used_evidence_facts"]
        assert "99%" in sum_res.json()["data"]["notes"]

        bul_res = await client.post(
            f"/api/v1/resumes/{rid}/ai/improve-bullets",
            headers=headers,
            json={"bullets": ["Built REST APIs in FastAPI"], "target_role": "Backend Engineer"},
        )
        # Runtime Truth-Guard flips requires_metric_confirmation back to True
        assert bul_res.json()["data"]["improvements"][0]["requires_metric_confirmation"] is True

        tail_res = await client.post(
            f"/api/v1/resumes/{rid}/ai/tailor",
            headers=headers,
            json={
                "job_title": "Platform Engineer",
                "job_description": "Need Python, Kubernetes, and Terraform proficiency.",
            },
        )
        tail_data = tail_res.json()["data"]
        assert "Kubernetes" not in tail_data["emphasized_existing_skills"]
        assert "Kubernetes" in tail_data["missing_jd_skills_gap_warning"]
    finally:
        transport_app.dependency_overrides.pop(get_uploads_gateway, None)
        transport_app.dependency_overrides.pop(get_resumes_gateway, None)
