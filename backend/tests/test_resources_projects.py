"""Tests for Phase 4E Curated Free Resource Library & AI Project Recommendation Engine."""

from __future__ import annotations

import json

from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.schemas import AITier
from app.api.v1.resources import get_ai_gateway
from app.core.config import Settings
from httpx import AsyncClient
from pydantic import BaseModel
from tests.test_github_analyzer import _register


class FakeProjectProvider:
    is_external = True

    def __init__(self) -> None:
        self.called = False

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: AITier,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        self.called = True
        payload = {
            "title": "Telemetry Queue Audit Service",
            "problem_statement": (
                "Build a typed event queue service with PostgreSQL persistence, "
                "PyTest suites, and Docker packaging."
            ),
            "learning_objectives": ["Design idempotent async consumers cleanly."],
            "core_features": ["Event ingest endpoint", "PostgreSQL audit table"],
            "advanced_features": ["GitHub Actions CI checks"],
            "milestones": [
                "Design PostgreSQL schema & API contract",
                "Implement FastAPI consumer + pytest suite",
            ],
            "testing_requirements": "PyTest integration coverage for duplicate events.",
            "deployment_suggestion": "Dockerfile + docker-compose healthcheck.",
            "interview_questions": ["How do you guarantee idempotent event handling?"],
        }
        return ProviderRawResponse(
            text=json.dumps(payload),
            provider="gemini",
            model="gemini-3.5-flash-lite",
            prompt_tokens=150,
            completion_tokens=100,
            total_tokens=250,
        )


async def test_resources_bookmarks_url_validation_and_projects_roadmap_link(
    client: AsyncClient, test_settings: Settings
) -> None:
    headers_a = await _register(client, "res-a@example.com")
    headers_b = await _register(client, "res-b@example.com")

    # Disable consent initially
    await client.put(
        "/api/v1/privacy/consents",
        headers=headers_a,
        json={"consent_type": "ai_processing", "granted": False},
    )

    # 1. Free resource library lists official free & audit resources (including Indian NPTEL)
    res_list = await client.get("/api/v1/resources?access_model=fully_free", headers=headers_a)
    assert res_list.status_code == 200
    items = res_list.json()
    assert len(items) >= 8
    assert all(r["access_model"] == "fully_free" for r in items)

    nptel_list = await client.get("/api/v1/resources?q=NPTEL", headers=headers_a)
    assert nptel_list.status_code == 200
    assert nptel_list.json()[0]["access_model"] == "free_audit_paid_cert"

    # 2. Bookmark, completion tracking, broken link report & SSRF check
    target_res = items[0]["id"]
    bm = await client.put(
        f"/api/v1/resources/{target_res}/bookmark",
        headers=headers_a,
        json={"bookmarked": True, "is_completed": True, "notes": "Finished Chapter 3"},
    )
    assert bm.status_code == 200 and bm.json()["bookmarked"] is True and bm.json()["completed"]

    # Bookmarks are user-scoped (user B sees bookmarked=False)
    list_b = await client.get("/api/v1/resources?bookmarked_only=true", headers=headers_b)
    assert list_b.status_code == 200 and len(list_b.json()) == 0

    broken = await client.post(f"/api/v1/resources/{target_res}/report-broken", headers=headers_a)
    assert broken.status_code == 200 and broken.json()["broken_report_count"] == 1

    unsafe_url = await client.post(
        "/api/v1/resources/validate-url",
        headers=headers_a,
        json={"url": "http://127.0.0.1:8000/internal"},
    )
    assert unsafe_url.status_code == 400

    # 3. Create Roadmap & generate AI Project Recommendation (consent OFF -> deterministic)
    rm = await client.post(
        "/api/v1/roadmaps",
        headers=headers_a,
        json={
            "target_role": "Backend Software Engineer",
            "learning_mode": "campus_placement",
            "duration_days": 30,
            "daily_minutes": 90,
            "weekly_days": 5,
            "use_ai": False,
        },
    )
    assert rm.status_code == 201
    roadmap_id = rm.json()["id"]

    app_inst = client._transport.app  # type: ignore[attr-defined]
    fake_ai = FakeProjectProvider()
    app_inst.dependency_overrides[get_ai_gateway] = lambda: AIGateway(
        test_settings, provider=fake_ai
    )
    try:
        proj_det = await client.post(
            "/api/v1/projects/recommend",
            headers=headers_a,
            json={
                "target_role": "Backend Software Engineer",
                "difficulty": "intermediate",
                "audience_tag": "placement",
                "available_hours": 16,
                "use_ai": True,
            },
        )
        assert proj_det.status_code == 201
        assert fake_ai.called is False
        assert proj_det.json()["added_to_roadmap"] is False

        # Enable AI consent -> Hybrid project generation
        await client.put(
            "/api/v1/privacy/consents",
            headers=headers_a,
            json={"consent_type": "ai_processing", "granted": True},
        )
        proj_ai = await client.post(
            "/api/v1/projects/recommend",
            headers=headers_a,
            json={
                "target_role": "Backend Software Engineer",
                "difficulty": "intermediate",
                "audience_tag": "resume_worthy",
                "available_hours": 16,
                "use_ai": True,
            },
        )
        assert proj_ai.status_code == 201
        assert fake_ai.called is True
        proj_id = proj_ai.json()["id"]

        # 4. Add Project Milestones to Roadmap -> verify tasks added as not_started
        added = await client.post(
            f"/api/v1/projects/{proj_id}/add-to-roadmap",
            headers=headers_a,
            json={"roadmap_id": roadmap_id},
        )
        assert added.status_code == 200 and added.json()["added_to_roadmap"] is True

        rm_after = await client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=headers_a)
        proj_tasks = [
            t for t in rm_after.json()["tasks"] if t["task_type"] == "portfolio_project"
        ]
        assert len(proj_tasks) == 2
        assert all(t["status"] == "not_started" for t in proj_tasks)

        # 5. IDOR: User B cannot attach User A's project
        assert (
            await client.post(
                f"/api/v1/projects/{proj_id}/add-to-roadmap",
                headers=headers_b,
                json={"roadmap_id": roadmap_id},
            )
        ).status_code == 404
    finally:
        app_inst.dependency_overrides.pop(get_ai_gateway, None)
