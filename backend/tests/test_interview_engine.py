"""Tests for Phase 6B Adaptive InterviewEngine, State Machine, Anti-Gaming & Multilingual."""

from __future__ import annotations

import json
import uuid

import pytest
from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.rate_limiter import AIRateLimiter
from app.ai.schemas import AITier
from app.api.v1.interviews import get_interview_ai_gateway
from app.core.config import Settings
from httpx import AsyncClient
from pydantic import BaseModel


class _FakeInterviewAIProvider:
    is_external = True

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: AITier,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        _ = user_prompt, schema, tier, timeout_seconds
        is_ta = "Tamil" in system_prompt
        payload = {
            "question_text": (
                "தயவுசெய்து REST API idempotency keys எவ்வாறு செயல்படுகின்றன என்பதை விளக்கவும்."
                if is_ta
                else "अपने प्रोजेक्ट में FastAPI और Redis idempotency का उदाहरण समझाएं।"
            ),
            "target_category": "rest_apis",
            "difficulty_tier": 2,
            "adaptive_action": "initial",
            "adaptive_reason": "Multilingual AI turn phrased safely.",
            "expected_concepts": ["idempotency key", "retry", "atomic state"],
            "bilingual_bridge_note": (
                "Use English terms: Idempotency-Key, HTTP POST, atomic commit."
            ),
            "interviewer_transition": "Let us inspect API reliability.",
        }
        return ProviderRawResponse(
            text=json.dumps(payload, ensure_ascii=False),
            model="fake-gemini-interview",
            provider="fake",
            total_tokens=95,
        )


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Engine Candidate",
            "persona": "fresher",
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_session_lifecycle_pause_resume_idempotency_and_anti_gaming(
    client: AsyncClient,
) -> None:
    headers_a = await _register(client, "engine-a@example.com")
    headers_b = await _register(client, "engine-b@example.com")

    # 1. Grounded context preview & memory consent guard notice
    ctx_res = await client.post(
        "/api/v1/interviews/context-preview",
        headers=headers_a,
        json={"use_interview_memory": True},
    )
    assert ctx_res.status_code == 200
    assert any("Interview Memory is disabled" in n for n in ctx_res.json()["privacy_notices"])

    # Foreign resume ID blocked cleanly (zero IDOR)
    assert (
        await client.post(
            "/api/v1/interviews/context-preview",
            headers=headers_a,
            json={"resume_id": str(uuid.uuid4())},
        )
    ).status_code == 404

    # 2. Create draft session without auto-start, then start -> pause -> resume recovery
    create_res = await client.post(
        "/api/v1/interviews/sessions",
        headers=headers_a,
        json={
            "interview_type": "backend",
            "mode": "text",
            "session_mode": "guided_practice",
            "difficulty": "adaptive",
            "experience_level": "entry",
            "question_count": 4,
            "categories": ["python"],
            "auto_start": False,
            "context_approved": False,
        },
    )
    assert create_res.status_code == 201
    sess = create_res.json()
    sess_id = sess["id"]
    assert sess["status"] == "draft"
    assert sess["record_audio_opt_in"] is False

    started = (
        await client.post(f"/api/v1/interviews/sessions/{sess_id}/start", headers=headers_a)
    ).json()
    assert started["status"] == "in_progress"
    assert len(started["turns"]) == 1
    first_turn_id = started["turns"][0]["id"]

    # Bookmark turn cleanly
    bm = await client.patch(
        f"/api/v1/interviews/sessions/{sess_id}/turns/{first_turn_id}/bookmark",
        headers=headers_a,
        json={"is_bookmarked": True, "bookmark_note": "Review this python point later"},
    )
    assert bm.status_code == 200
    assert bm.json()["is_bookmarked"] is True

    # Pause & Resume recovery preserves unanswered turn intact
    paused = (
        await client.post(
            f"/api/v1/interviews/sessions/{sess_id}/pause?elapsed_seconds=45",
            headers=headers_a,
        )
    ).json()
    assert paused["status"] == "paused"
    assert paused["elapsed_seconds"] == 45

    resumed = (
        await client.post(f"/api/v1/interviews/sessions/{sess_id}/resume", headers=headers_a)
    ).json()
    assert resumed["status"] == "in_progress"
    assert len(resumed["turns"]) == 1

    # Clarify action answers guidance without advancing question count
    clar = await client.post(
        f"/api/v1/interviews/sessions/{sess_id}/turns",
        headers=headers_a,
        json={"action": "clarify"},
    )
    assert clar.status_code == 200
    assert clar.json()["clarification_text"]
    assert len(clar.json()["session"]["turns"]) == 1

    # 3. Anti-gaming check: 220+ rambling buzzword-free words must NOT raise difficulty!
    verbose_fluff = " ".join(["basically actually honestly generally speaking okay"] * 45)
    t1_res = await client.post(
        f"/api/v1/interviews/sessions/{sess_id}/turns",
        headers=headers_a,
        json={
            "answer_text": verbose_fluff,
            "client_turn_id": "turn-1-client-key",
            "duration_seconds": 30.0,
        },
    )
    assert t1_res.status_code == 200
    t1 = t1_res.json()
    assert t1["session"]["current_difficulty_tier"] == 1  # stepped down, NOT up
    assert t1["next_turn"]["adaptive_action"] == "simplify"

    # Idempotent retry returns same state without creating turn 3!
    t1_replay = await client.post(
        f"/api/v1/interviews/sessions/{sess_id}/turns",
        headers=headers_a,
        json={"answer_text": "duplicate click", "client_turn_id": "turn-1-client-key"},
    )
    assert t1_replay.status_code == 200
    assert t1_replay.json()["idempotent_replay"] is True
    assert len(t1_replay.json()["session"]["turns"]) == 2

    # User B cannot access or mutate User A's session
    assert (
        await client.get(f"/api/v1/interviews/sessions/{sess_id}", headers=headers_b)
    ).status_code == 404

    # Cancel finishes cleanly
    cancelled = await client.post(
        f"/api/v1/interviews/sessions/{sess_id}/cancel", headers=headers_a
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_assessment_hides_rubrics_and_multilingual_turns_work(
    client: AsyncClient,
) -> None:
    headers = await _register(client, "assess-lang@example.com")
    await client.put(
        "/api/v1/privacy/consents",
        headers=headers,
        json={"consent_type": "ai_processing", "granted": True},
    )

    app = client._transport.app  # type: ignore[attr-defined]

    def _fake_gw() -> AIGateway:
        return AIGateway(
            Settings(ai_provider="gemini", gemini_api_key="synthetic-fake-key-for-unit-test"),
            provider=_FakeInterviewAIProvider(),
            rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=60),
        )

    app.dependency_overrides[get_interview_ai_gateway] = _fake_gw
    try:
        # 1. Tamil language session uses AI gateway cleanly
        ta_sess = await client.post(
            "/api/v1/interviews/sessions",
            headers=headers,
            json={
                "interview_type": "backend",
                "language": "ta",
                "bilingual_support": True,
                "question_count": 2,
                "categories": ["rest_apis"],
            },
        )
        assert ta_sess.status_code == 201
        ta_data = ta_sess.json()
        assert "idempotency" in ta_data["turns"][0]["question_text"].lower()
        assert "Idempotency-Key" in ta_data["turns"][0]["question_text"]
        await client.post(f"/api/v1/interviews/sessions/{ta_data['id']}/cancel", headers=headers)

        # 2. Assessment mode hides per-turn evaluation until completed
        assess = (
            await client.post(
                "/api/v1/interviews/sessions",
                headers=headers,
                json={
                    "interview_type": "technical",
                    "session_mode": "assessment",
                    "language": "hi",
                    "question_count": 2,
                    "categories": ["python"],
                },
            )
        ).json()
        a_id = assess["id"]
        step1 = (
            await client.post(
                f"/api/v1/interviews/sessions/{a_id}/turns",
                headers=headers,
                json={"answer_text": "Immutable tuples stay hashable whereas mutable lists vary."},
            )
        ).json()
        assert step1["completed"] is False
        assert step1["submitted_turn"]["evaluation"] is None
        assert step1["submitted_turn"]["adaptive_reason"] == ""

        # Finish assessment cleanly -> evaluations become readable afterward
        step2 = (
            await client.post(
                f"/api/v1/interviews/sessions/{a_id}/turns",
                headers=headers,
                json={"action": "end_early", "answer_text": "Completed second prompt."},
            )
        ).json()
        assert step2["completed"] is True
        assert step2["session"]["status"] == "completed"
        assert step2["submitted_turn"]["evaluation"] is not None
    finally:
        app.dependency_overrides.pop(get_interview_ai_gateway, None)
