"""Tests for Phase 6D Company Prep Packs (13), STAR Coach & System Design Studio."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Studio Tester",
            "persona": "student",
        },
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_all_13_company_packs_star_coach_and_system_design(client: AsyncClient) -> None:
    headers = await _register(client, "studio-6d@example.com")

    # 1. All 13 company prep packs seed with verified public HTTPS URLs & disclaimers
    packs_res = await client.get("/api/v1/interviews/company-packs", headers=headers)
    assert packs_res.status_code == 200
    packs = packs_res.json()
    assert len(packs) == 13
    slugs = {p["slug"] for p in packs}
    assert slugs == {
        "google",
        "microsoft",
        "amazon",
        "meta",
        "apple",
        "netflix",
        "atlassian",
        "uber",
        "stripe",
        "razorpay",
        "zoho",
        "tcs",
        "infosys",
    }
    for pack in packs:
        assert "no official affiliation" in pack["disclaimer"].lower()
        assert pack["verified_date"] == "2026-12-03"
        assert len(pack["source_urls"]) >= 1
        assert all(s["url"].startswith("https://") for s in pack["source_urls"])

    # Filter by fintech
    fin_res = await client.get(
        "/api/v1/interviews/company-packs?company_type=fintech", headers=headers
    )
    assert [p["slug"] for p in fin_res.json()] == ["razorpay"]

    # 2. STAR Coach validates individual 'I' action & flags missing verified metrics
    weak_star = await client.post(
        "/api/v1/interviews/star-coach",
        headers=headers,
        json={
            "prompt": "Tell me about resolving a production issue.",
            "situation": "Our checkout API slowed down.",
            "task": "Fix it quickly.",
            "action": "We looked at logs and we restarted servers.",
            "result": "Things got better.",
        },
    )
    assert weak_star.status_code == 200
    w_data = weak_star.json()
    assert w_data["requires_metric_confirmation"] is True
    assert any("we" in warn.lower() for warn in w_data["warnings"])

    strong_star = await client.post(
        "/api/v1/interviews/star-coach",
        headers=headers,
        json={
            "prompt": "Tell me about optimizing a query bottleneck.",
            "situation": "Our dashboard Postgres query timed out during weekly cohort syncs.",
            "task": "I owned reducing query latency below 200ms before Monday release.",
            "action": (
                "I captured EXPLAIN ANALYZE, added a composite `(user_id, created_at)` index, "
                "and verified zero N+1 selects in SQLAlchemy."
            ),
            "result": "Reduced p95 latency by 82% (950ms to 170ms) verified in CI profiling.",
        },
    )
    assert strong_star.status_code == 200
    s_data = strong_star.json()
    assert s_data["requires_metric_confirmation"] is False
    assert s_data["overall_star_score_est"] >= 90.0

    # 3. System Design Scenarios & interactive block evaluator
    scen_res = await client.get("/api/v1/interviews/system-design/scenarios", headers=headers)
    assert scen_res.status_code == 200
    scenarios = scen_res.json()
    assert len(scenarios) >= 4

    eval_res = await client.post(
        "/api/v1/interviews/system-design/evaluate",
        headers=headers,
        json={
            "scenario_slug": "url-shortener",
            "components": ["Client", "API Gateway", "FastAPI", "Redis Cache", "PostgreSQL"],
            "connections": ["Client->API Gateway", "API Gateway->FastAPI", "FastAPI->Redis Cache"],
            "requirements_notes": (
                "10k redirects per second read heavy, custom short codes, 302 semantics."
            ),
            "capacity_notes": (
                "10000 RPS reads requires ~80 MB/s metadata and 100GB 5-year storage."
            ),
            "data_model_notes": (
                "PostgreSQL links table indexed cleanly by short_code PK plus expires_at."
            ),
            "tradeoffs_notes": "Cache hot keys in Redis with jittered TTL; validate URL schemes.",
        },
    )
    assert eval_res.status_code == 200
    assert eval_res.json()["readiness_estimate"] >= 90.0
