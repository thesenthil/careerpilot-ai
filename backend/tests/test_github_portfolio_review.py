"""Tests for Phase 4B AI Portfolio Reviewer, 4-tier evidence breakdown, consent, and approval."""

from __future__ import annotations

import json

from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.schemas import AITier
from app.api.v1.github import get_ai_gateway, get_github_client
from app.core.config import Settings
from httpx import AsyncClient
from pydantic import BaseModel
from tests.test_github_analyzer import _make_mock_github_client, _register


class FakePortfolioProvider:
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
            "review_summary": (
                "Strong backend Python repository with tests, Docker, and CI. "
                "Add a live demo URL to elevate recruiter evaluation."
            ),
            "missing_evidence": ["No live production URL verified yet."],
            "readme_improvements": ["Add architecture diagram and example curl output."],
            "testing_improvements": ["Include async DB integration test badge in README."],
            "deployment_improvements": ["Publish live health URL on Render/Fly.io."],
            "portfolio_organization": ["Pin career-api at top of profile."],
            "project_suggestions": [
                {
                    "repo_full_name": "octodev/career-api",
                    "recruiter_summary": "Verified FastAPI + PostgreSQL service with CI & Docker.",
                    "resume_bullets": [
                        "Built career-api backend with FastAPI, asyncpg, Docker, and GitHub CI."
                    ],
                }
            ],
        }
        return ProviderRawResponse(
            text=json.dumps(payload),
            provider="gemini",
            model="gemini-3.5-flash-lite",
            prompt_tokens=180,
            completion_tokens=110,
            total_tokens=290,
        )


async def test_portfolio_report_consent_and_explicit_approval_import(
    client: AsyncClient, test_settings: Settings
) -> None:
    headers_a = await _register(client, "portfolio-a@example.com")
    headers_b = await _register(client, "portfolio-b@example.com")

    # Disable consent initially
    await client.put(
        "/api/v1/privacy/consents",
        headers=headers_a,
        json={"consent_type": "ai_processing", "granted": False},
    )

    prof = await client.post(
        "/api/v1/profiles",
        headers=headers_a,
        json={"name": "Backend SWE", "headline": "Backend Developer"},
    )
    assert prof.status_code == 201
    profile_id = prof.json()["id"]
    sk_res = await client.post(
        f"/api/v1/profiles/{profile_id}/skills",
        headers=headers_a,
        json={"name": "GraphQL", "skill_type": "technical", "category": "API"},
    )
    assert sk_res.status_code == 201

    app_inst = client._transport.app  # type: ignore[attr-defined]
    app_inst.dependency_overrides[get_github_client] = lambda: _make_mock_github_client(
        test_settings, mode="normal"
    )
    fake_ai = FakePortfolioProvider()
    app_inst.dependency_overrides[get_ai_gateway] = lambda: AIGateway(
        test_settings, provider=fake_ai
    )
    try:
        conn_res = await client.post(
            "/api/v1/github/analyze",
            headers=headers_a,
            json={"github_target": "octodev", "profile_id": profile_id},
        )
        assert conn_res.status_code == 201
        conn_id = conn_res.json()["id"]

        # 1. Consent OFF -> AI provider NEVER invoked, deterministic report succeeds
        rep_det = await client.post(
            f"/api/v1/github/connections/{conn_id}/portfolio-report",
            headers=headers_a,
            json={"target_role": "Backend Engineer", "profile_id": profile_id, "use_ai": True},
        )
        assert rep_det.status_code == 201
        assert fake_ai.called is False
        d1 = rep_det.json()
        assert d1["generation_mode"] == "deterministic"
        assert "not an employer rating" in d1["score_disclaimer"].lower()
        assert "GraphQL" in d1["evidence_breakdown_json"]["self_reported"]
        assert len(d1["evidence_breakdown_json"]["verified_repository"]) > 0

        # Critical rule: analyzing portfolio MUST NOT auto-add projects or inferred skills
        prof_check = await client.get(f"/api/v1/profiles/{profile_id}", headers=headers_a)
        assert len(prof_check.json()["projects"]) == 0
        assert [s["name"] for s in prof_check.json()["skills"]] == ["GraphQL"]

        # 2. Enable consent -> hybrid AI review runs cleanly
        await client.put(
            "/api/v1/privacy/consents",
            headers=headers_a,
            json={"consent_type": "ai_processing", "granted": True},
        )
        rep_ai = await client.post(
            f"/api/v1/github/connections/{conn_id}/portfolio-report",
            headers=headers_a,
            json={"target_role": "Backend Engineer", "profile_id": profile_id, "use_ai": True},
        )
        assert rep_ai.status_code == 201
        assert fake_ai.called is True
        d2 = rep_ai.json()
        assert d2["generation_mode"] == "hybrid_ai"

        # 3. Historical reports persist & IDOR isolation holds
        hist = await client.get(
            f"/api/v1/github/reports?connection_id={conn_id}", headers=headers_a
        )
        assert hist.status_code == 200
        assert len(hist.json()) == 2
        assert (
            await client.get(f"/api/v1/github/reports/{d2['id']}", headers=headers_b)
        ).status_code == 404

        # 4. Explicit User Approval Import adds ONLY approved projects & skills
        sug = d2["resume_project_suggestions_json"][0]
        imp = await client.post(
            f"/api/v1/github/reports/{d2['id']}/import-to-profile",
            headers=headers_a,
            json={
                "profile_id": profile_id,
                "approved_projects": [
                    {
                        "repo_full_name": sug["repo_full_name"],
                        "project_name": sug["project_name"],
                        "url": sug["url"],
                        "tech_stack": sug["tech_stack"],
                        "bullets_md": "\n".join(f"- {b}" for b in sug["resume_bullets"]),
                    }
                ],
                "approved_skills": ["FastAPI", "GraphQL"],  # GraphQL duplicate skipped cleanly
            },
        )
        assert imp.status_code == 200
        assert imp.json()["added_projects"] == 1
        assert imp.json()["added_skills"] == 1
        assert imp.json()["skipped_duplicates"] == 1

        prof_after = await client.get(f"/api/v1/profiles/{profile_id}", headers=headers_a)
        assert len(prof_after.json()["projects"]) == 1
        assert {s["name"] for s in prof_after.json()["skills"]} == {"GraphQL", "FastAPI"}
    finally:
        app_inst.dependency_overrides.pop(get_github_client, None)
        app_inst.dependency_overrides.pop(get_ai_gateway, None)
