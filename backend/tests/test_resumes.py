"""AI Resume Builder, versioning, duplication, grounded AI writing, and IDOR tests."""

import json
from typing import Any

import pymupdf
from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.rate_limiter import AIRateLimiter
from app.api.v1.resumes import get_ai_gateway
from app.core.config import Settings
from app.main import create_app
from httpx import AsyncClient
from pydantic import BaseModel


class _FakeResumeLLM:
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
        name = schema.__name__
        if name == "ResumeSummarySuggestionAI":
            payload: dict[str, Any] = {
                "suggested_summary": ("Backend developer experienced in Python and FastAPI APIs."),
                "used_evidence_facts": ["Python", "FastAPI"],
                "notes": "Grounded in profile skills.",
            }
        elif name == "BulletImprovementBatchAI":
            payload = {
                "improvements": [
                    {
                        "original_bullet": "Built REST APIs in FastAPI",
                        "improved_bullet": "Architected and delivered FastAPI REST APIs",
                        "action_verbs_suggested": ["Architected", "Engineered", "Delivered"],
                        "grammar_notes": "Stronger active lead verb.",
                        "requires_metric_confirmation": True,
                    }
                ]
            }
        else:
            payload = {
                "tailored_summary": "Backend engineer aligned with Python backend services.",
                "bullet_rewrites": [],
                "emphasized_existing_skills": ["Python", "FastAPI"],
                "missing_jd_skills_gap_warning": ["Kubernetes"],
            }
        return ProviderRawResponse(
            text=json.dumps(payload),
            model="gemini-3.5-flash-lite",
            provider="gemini",
            prompt_tokens=80,
            completion_tokens=40,
            total_tokens=120,
        )


async def _register(client: AsyncClient, email: str, name: str) -> str:
    res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": name},
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


async def test_resume_builder_lifecycle_versions_and_idor(client: AsyncClient) -> None:
    token_a = await _register(client, "builder_a@example.com", "Builder A")
    token_b = await _register(client, "builder_b@example.com", "Builder B")

    # Populate User A's profile first
    profs = await client.get("/api/v1/profiles", headers={"Authorization": f"Bearer {token_a}"})
    pid = profs.json()[0]["id"]
    await client.post(
        f"/api/v1/profiles/{pid}/skills",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "Python", "skill_type": "technical"},
    )
    await client.post(
        f"/api/v1/profiles/{pid}/experiences",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"role": "SWE", "company": "Acme", "bullets_md": "- Built REST APIs in FastAPI"},
    )

    # 1. Create resume from Master Profile with student_fresher template
    from_prof = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "Backend Resume",
            "template_id": "student_fresher",
            "source_mode": "profile",
            "profile_id": pid,
        },
    )
    assert from_prof.status_code == 201
    rid = from_prof.json()["id"]
    assert from_prof.json()["content_json"]["technical_skills"] == ["Python"]
    assert from_prof.json()["section_order_json"][1] == "education"

    # 2. Update headline & create snapshot v2
    upd = await client.patch(
        f"/api/v1/resumes/{rid}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "template_id": "technical_dev",
            "content_json": {
                **from_prof.json()["content_json"],
                "headline": "Systems & Backend Engineer",
            },
        },
    )
    assert upd.status_code == 200
    assert upd.json()["template_id"] == "technical_dev"

    ver = await client.post(
        f"/api/v1/resumes/{rid}/versions",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"change_note": "Updated headline"},
    )
    assert ver.status_code == 201
    assert ver.json()["version_number"] == 2

    # List versions & restore v1
    versions = await client.get(
        f"/api/v1/resumes/{rid}/versions", headers={"Authorization": f"Bearer {token_a}"}
    )
    assert len(versions.json()) == 2
    v1_id = versions.json()[-1]["id"]
    restored = await client.post(
        f"/api/v1/resumes/{rid}/versions/{v1_id}/restore",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert restored.status_code == 200
    assert restored.json()["template_id"] == "student_fresher"

    # 3. Duplicate resume
    dup = await client.post(
        f"/api/v1/resumes/{rid}/duplicate", headers={"Authorization": f"Bearer {token_a}"}
    )
    assert dup.status_code == 201
    assert "(Copy)" in dup.json()["title"]

    # 4. Create from uploaded PDF
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Builder A\nSkills\nDocker, FastAPI")
    up = await client.post(
        "/api/v1/uploads",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("cv.pdf", bytes(doc.tobytes()), "application/pdf")},
    )
    assert up.status_code == 201
    from_up = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "Imported CV",
            "template_id": "modern_minimal",
            "source_mode": "upload",
            "upload_id": up.json()["id"],
        },
    )
    assert from_up.status_code == 201
    assert "Docker" in from_up.json()["content_json"]["technical_skills"]

    # 5. IDOR isolation
    assert (
        await client.get(f"/api/v1/resumes/{rid}", headers={"Authorization": f"Bearer {token_b}"})
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/resumes/{rid}", headers={"Authorization": f"Bearer {token_b}"}
        )
    ).status_code == 404


async def test_resume_ai_writing_requires_approval_and_is_grounded(
    client: AsyncClient, test_settings: Settings
) -> None:
    app = create_app(test_settings)
    # Reuse client's existing app overrides and add mocked AIGateway
    from app.core.db import get_db_session

    # Access underlying app from ASGITransport
    transport_app = client._transport.app  # type: ignore[attr-defined]
    assert transport_app is not None
    _ = (app, get_db_session)

    transport_app.dependency_overrides[get_ai_gateway] = lambda: AIGateway(
        test_settings,
        provider=_FakeResumeLLM(),
        rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=20),
    )

    token = await _register(client, "aiwriter@example.com", "AI Writer")
    created = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "AI Test Resume", "template_id": "professional", "source_mode": "blank"},
    )
    rid = created.json()["id"]

    sum_res = await client.post(
        f"/api/v1/resumes/{rid}/ai/summary",
        headers={"Authorization": f"Bearer {token}"},
        json={"target_role": "Backend Engineer"},
    )
    assert sum_res.status_code == 200
    assert "FastAPI" in sum_res.json()["data"]["suggested_summary"]

    # Verify summary was NOT applied automatically until user explicitly PATCHes
    current = await client.get(
        f"/api/v1/resumes/{rid}", headers={"Authorization": f"Bearer {token}"}
    )
    assert current.json()["content_json"]["summary"] == ""

    bul_res = await client.post(
        f"/api/v1/resumes/{rid}/ai/improve-bullets",
        headers={"Authorization": f"Bearer {token}"},
        json={"bullets": ["Built REST APIs in FastAPI"], "target_role": "Backend Engineer"},
    )
    assert bul_res.status_code == 200
    assert bul_res.json()["data"]["improvements"][0]["requires_metric_confirmation"] is True

    tail_res = await client.post(
        f"/api/v1/resumes/{rid}/ai/tailor",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "job_title": "Backend Engineer",
            "job_description": "Looking for Python, FastAPI, and Kubernetes experience.",
        },
    )
    assert tail_res.status_code == 200
    assert "Kubernetes" in tail_res.json()["data"]["missing_jd_skills_gap_warning"]
