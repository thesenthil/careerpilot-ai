"""Tests for Phase 6A Interview Catalog, Personas, Hidden Rubrics & Privacy Consent Defaults."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


async def _register_token(client: AsyncClient, email: str) -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Catalog Tester",
            "persona": "student",
        },
    )
    assert resp.status_code == 201, resp.text
    return str(resp.json()["access_token"])


@pytest.mark.asyncio
async def test_phase6_default_consents_off(client: AsyncClient) -> None:
    token = await _register_token(client, "consents-6a@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    resp = await client.get("/api/v1/privacy/consents", headers=headers)
    assert resp.status_code == 200
    consents = {item["consent_type"]: item["granted"] for item in resp.json()}
    assert consents["voice_audio_recording"] is False
    assert consents["interview_memory"] is False
    assert consents["microphone_speech"] is False
    assert consents["external_speech_provider"] is False


@pytest.mark.asyncio
async def test_catalog_categories_personas_questions_and_hidden_rubrics(
    client: AsyncClient,
) -> None:
    token_a = await _register_token(client, "catalog-6a@example.com")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    token_b = await _register_token(client, "catalog-6b@example.com")
    headers_b = {"Authorization": f"Bearer {token_b}"}

    cat_resp = await client.get("/api/v1/interviews/categories", headers=headers_a)
    assert cat_resp.status_code == 200
    cats = cat_resp.json()
    assert len(cats) == 31
    assert sum(c["question_count"] for c in cats) == 310

    persona_resp = await client.get("/api/v1/interviews/personas", headers=headers_a)
    assert persona_resp.status_code == 200
    personas = persona_resp.json()
    assert len(personas) == 9
    assert all("Simulated educational persona" in p["disclaimer"] for p in personas)

    list_resp = await client.get(
        "/api/v1/interviews/questions?category=python&limit=20&offset=0", headers=headers_a
    )
    assert list_resp.status_code == 200
    payload = list_resp.json()
    assert payload["total"] == 10
    assert len(payload["items"]) == 10

    first_id = payload["items"][0]["id"]
    detail_open = await client.get(f"/api/v1/interviews/questions/{first_id}", headers=headers_a)
    assert detail_open.status_code == 200
    assert len(detail_open.json()["expected_concepts"]) >= 3
    assert detail_open.json()["rubrics_redacted"] is False

    detail_hidden = await client.get(
        f"/api/v1/interviews/questions/{first_id}?hide_rubric_keys=true", headers=headers_a
    )
    assert detail_hidden.status_code == 200
    hidden = detail_hidden.json()
    assert hidden["rubrics_redacted"] is True
    assert hidden["expected_concepts"] == []
    assert hidden["common_mistakes"] == []
    assert hidden["example_answer"] == ""
    assert hidden["educational_explanation"] == ""
    assert all(r["hidden_answer_key_notes"] is None for r in hidden["rubrics"])

    # Create user-owned assessment-only custom question and verify zero IDOR leakage
    create_resp = await client.post(
        "/api/v1/interviews/questions",
        headers=headers_b,
        json={
            "category_slug": "python",
            "topic": "Private Custom Question",
            "question_type": "technical",
            "difficulty": "hard",
            "experience_level": "mid",
            "prompt_md": "Private custom assessment prompt visible only to owner User B.",
            "expected_concepts": ["Confidential key point"],
            "common_mistakes": ["Hidden trap"],
            "follow_up_prompts": ["Explain tradeoff"],
            "educational_explanation": "Confidential explanation",
            "example_answer": "Confidential answer",
            "is_assessment_only": True,
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["rubrics_redacted"] is True  # is_assessment_only strips secret keys
    other_q_id = created["id"]

    # User A cannot read User B's custom question
    forbidden = await client.get(f"/api/v1/interviews/questions/{other_q_id}", headers=headers_a)
    assert forbidden.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_interview_catalog_rejected(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/interviews/categories")
    assert resp.status_code == 401
