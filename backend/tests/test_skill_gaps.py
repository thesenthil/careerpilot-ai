"""Tests for Phase 4C Skill Taxonomy, Hybrid Multi-Source Skill Gap Analyzer, and IDOR."""

from __future__ import annotations

import json

from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.schemas import AITier
from app.api.v1.github import get_github_client
from app.api.v1.skills import get_ai_gateway
from app.core.config import Settings
from httpx import AsyncClient
from pydantic import BaseModel
from tests.test_github_analyzer import _make_mock_github_client, _register


class FakeSkillGapProvider:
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
            "executive_summary": (
                "Prioritize Kubernetes after container mastery and build React tests using "
                "your existing FastAPI/PyTest habits."
            ),
            "priority_guidance": [
                {
                    "skill_name": "Kubernetes",
                    "recommendation": (
                        "Practice Deployment & Service YAML atop existing Docker skills."
                    ),
                    "transferable_context": "Builds on Docker containers.",
                }
            ],
            "next_actions": ["Deploy career-api with Kubernetes minikube manifest."],
        }
        return ProviderRawResponse(
            text=json.dumps(payload),
            provider="gemini",
            model="gemini-3.5-flash-lite",
            prompt_tokens=160,
            completion_tokens=95,
            total_tokens=255,
        )


async def test_skill_taxonomy_hybrid_gap_classification_and_idor(
    client: AsyncClient, test_settings: Settings
) -> None:
    headers_a = await _register(client, "skills-a@example.com")
    headers_b = await _register(client, "skills-b@example.com")

    # Disable consent initially
    await client.put(
        "/api/v1/privacy/consents",
        headers=headers_a,
        json={"consent_type": "ai_processing", "granted": False},
    )

    # 1. Verify Taxonomy catalog categories & aliases
    tax_res = await client.get("/api/v1/skills/taxonomy", headers=headers_a)
    assert tax_res.status_code == 200
    tax = tax_res.json()
    assert {
        "programming_language",
        "framework",
        "database",
        "tool",
        "cloud",
        "certification",
        "soft_skill",
        "domain",
        "interview_competency",
    }.issubset(set(tax["categories"]))
    k8s_node = next(s for s in tax["skills"] if s["slug"] == "kubernetes")
    assert "k8s" in k8s_node["aliases"]
    assert "docker" in k8s_node["prerequisites"]

    # 2. Create profile with self-reported skill (GraphQL L4) & beginner unknown skill (Java L1)
    prof = await client.post(
        "/api/v1/profiles",
        headers=headers_a,
        json={
            "name": "Backend Profile",
            "headline": "Backend Developer",
            "experience_level": "fresher",
        },
    )
    assert prof.status_code == 201
    profile_id = prof.json()["id"]
    await client.post(
        f"/api/v1/profiles/{profile_id}/skills",
        headers=headers_a,
        json={"name": "Redis", "skill_type": "technical", "category": "Data", "proficiency": 4},
    )
    await client.post(
        f"/api/v1/profiles/{profile_id}/skills",
        headers=headers_a,
        json={"name": "Java", "skill_type": "technical", "category": "Lang", "proficiency": 1},
    )

    # 3. Connect GitHub (evidences Python, FastAPI, PostgreSQL, Docker, PyTest)
    app_inst = client._transport.app  # type: ignore[attr-defined]
    app_inst.dependency_overrides[get_github_client] = lambda: _make_mock_github_client(
        test_settings, mode="normal"
    )
    fake_ai = FakeSkillGapProvider()
    app_inst.dependency_overrides[get_ai_gateway] = lambda: AIGateway(
        test_settings, provider=fake_ai
    )
    try:
        gh_res = await client.post(
            "/api/v1/github/analyze",
            headers=headers_a,
            json={"github_target": "octodev", "profile_id": profile_id},
        )
        assert gh_res.status_code == 201

        # 4. Multi-JD frequency weighting & alias resolution ('k8s', 'MySQL')
        jd1 = await client.post(
            "/api/v1/jobs",
            headers=headers_a,
            json={
                "title": "Backend SWE I",
                "company": "FinGrid",
                "raw_description": (
                    "Required Qualifications:\n"
                    "- Python, FastAPI, PostgreSQL, Docker, k8s\n"
                    "Preferred:\n"
                    "- MySQL, Java, Redis, REST APIs"
                ),
            },
        )
        jd2 = await client.post(
            "/api/v1/jobs",
            headers=headers_a,
            json={
                "title": "Platform SWE",
                "company": "CloudPay",
                "raw_description": (
                    "Required Qualifications:\n"
                    "- Python, k8s, FastAPI, GitHub Actions\n"
                ),
            },
        )
        assert jd1.status_code == 201 and jd2.status_code == 201

        # 5. Consent OFF -> Deterministic multi-source Skill Gap Analysis
        rep_det = await client.post(
            "/api/v1/skills/gap-analysis",
            headers=headers_a,
            json={
                "target_role": "Backend Software Engineer",
                "career_goal_label": "Product Backend Placement",
                "learning_mode": "campus_placement",
                "profile_id": profile_id,
                "job_posting_ids": [jd1.json()["id"], jd2.json()["id"]],
                "custom_target_skills": ["AWS"],
                "use_ai": True,
            },
        )
        assert rep_det.status_code == 201, rep_det.text
        assert fake_ai.called is False
        d = rep_det.json()
        assert d["generation_mode"] == "deterministic"
        assert "formula" in d["scoring_methodology_json"]
        disc_low = d["score_disclaimer"].lower()
        assert "not proof" in disc_low or "never claims" in disc_low

        by_slug = {it["canonical_slug"]: it for it in d["items"]}
        # GitHub artifact evidence
        assert by_slug["fastapi"]["evidence_status"] == "evidence_supported"
        assert any("GitHub Repo" in src for src in by_slug["fastapi"]["evidence_sources_json"])
        # Self-reported high proficiency without repo/project
        assert by_slug["redis"]["evidence_status"] == "self_reported"
        # Transferable related match: MySQL missing directly, related to GitHub PostgreSQL!
        assert by_slug["mysql"]["evidence_status"] == "partially_matched"
        assert len(by_slug["mysql"]["transferable_from_json"]) > 0
        # Multi-JD required gap (k8s appeared in both JDs) -> partial/missing with freq >= 2
        assert by_slug["kubernetes"]["frequency_across_jds"] >= 2
        # Beginner Java L1 -> unknown
        assert by_slug["java"]["evidence_status"] == "unknown"

        # 6. Enable AI consent -> Hybrid AI guidance works
        await client.put(
            "/api/v1/privacy/consents",
            headers=headers_a,
            json={"consent_type": "ai_processing", "granted": True},
        )
        rep_ai = await client.post(
            "/api/v1/skills/gap-analysis",
            headers=headers_a,
            json={
                "target_role": "Backend Software Engineer",
                "profile_id": profile_id,
                "job_posting_ids": [jd1.json()["id"]],
                "use_ai": True,
            },
        )
        assert rep_ai.status_code == 201
        assert fake_ai.called is True
        assert rep_ai.json()["generation_mode"] == "hybrid_ai"

        # 7. IDOR: User B gets 404 accessing User A's report
        assert (
            await client.get(f"/api/v1/skills/reports/{d['id']}", headers=headers_b)
        ).status_code == 404
        assert (
            await client.delete(f"/api/v1/skills/reports/{d['id']}", headers=headers_b)
        ).status_code == 404
    finally:
        app_inst.dependency_overrides.pop(get_github_client, None)
        app_inst.dependency_overrides.pop(get_ai_gateway, None)
