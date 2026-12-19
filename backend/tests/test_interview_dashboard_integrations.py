"""Tests for Phase 6F Interview Analytics, Self-Confidence, Coaching & Roadmap Integration."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Interview Analytics Tester",
            "persona": "student",
        },
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_uninflated_analytics_confidence_coaching_and_roadmap_add(
    client: AsyncClient,
) -> None:
    headers_a = await _register(client, "analytics-6f-a@example.com")
    headers_b = await _register(client, "analytics-6f-b@example.com")

    # 1. Brand-new user never gets inflated baseline readiness scores
    empty = await client.get("/api/v1/interviews/analytics", headers=headers_a)
    assert empty.status_code == 200
    empty_data = empty.json()
    assert empty_data["completed_sessions"] == 0
    assert empty_data["technical_readiness_est"] == 0.0
    assert empty_data["behavioral_star_est"] == 0.0
    assert empty_data["communication_pacing_est"] == 0.0
    assert empty_data["topic_coverage_pct"] == 0.0
    assert empty_data["self_reported_confidence_avg"] is None
    assert "technical_readiness_est" in empty_data["scoring_formulas"]
    assert "never" in empty_data["limitations_notice"].lower()

    # 2. Create & complete a 2-turn SQL/Technical session cleanly
    sess = (
        await client.post(
            "/api/v1/interviews/sessions",
            headers=headers_a,
            json={
                "interview_type": "sql_database",
                "mode": "text",
                "session_mode": "guided_practice",
                "question_count": 2,
                "target_role": "Backend Engineer",
                "language": "en",
            },
        )
    ).json()
    sid = sess["id"]
    await client.post(f"/api/v1/interviews/sessions/{sid}/start", headers=headers_a)

    # Cannot submit confidence before session completion
    early_conf = await client.post(
        f"/api/v1/interviews/sessions/{sid}/confidence",
        headers=headers_a,
        json={"confidence": 5},
    )
    assert early_conf.status_code == 400

    # Turn 1 brief partial answer, Turn 2 skipped -> guarantees missed concepts + completion
    await client.post(
        f"/api/v1/interviews/sessions/{sid}/turns",
        headers=headers_a,
        json={
            "answer_text": "Indexes speed up reads via B-tree lookups.",
            "answer_source": "text",
            "duration_seconds": 10.0,
        },
    )
    step2 = (
        await client.post(
            f"/api/v1/interviews/sessions/{sid}/turns",
            headers=headers_a,
            json={
                "answer_text": "GROUP BY aggregates rows cleanly with HAVING filters.",
                "answer_source": "text",
                "duration_seconds": 12.0,
            },
        )
    ).json()
    assert step2["completed"] is True

    pre_analytics = (await client.get("/api/v1/interviews/analytics", headers=headers_a)).json()
    tech_before = pre_analytics["technical_readiness_est"]

    # Submit high self-confidence (5/5): stored separately without inflating rubric score
    conf_res = await client.post(
        f"/api/v1/interviews/sessions/{sid}/confidence",
        headers=headers_a,
        json={"confidence": 5},
    )
    assert conf_res.status_code == 200
    assert conf_res.json()["self_reported_confidence"] == 5

    analytics = (await client.get("/api/v1/interviews/analytics", headers=headers_a)).json()
    assert analytics["completed_sessions"] == 1
    assert analytics["total_answered_turns"] == 2
    assert analytics["technical_readiness_est"] == tech_before
    assert analytics["self_reported_confidence_avg"] == 5.0
    assert analytics["mode_breakdown"]["text"] == 1
    assert len(analytics["category_breakdown"]) >= 1
    assert len(analytics["recent_trend"]) == 1
    assert analytics["recent_trend"][0]["self_reported_confidence"] == 5

    # 3. Cross-module Post-Interview Coaching links Coding, SQL, Resources & Roadmap tasks
    coaching_res = await client.get(
        f"/api/v1/interviews/sessions/{sid}/coaching", headers=headers_a
    )
    assert coaching_res.status_code == 200
    coaching = coaching_res.json()
    assert coaching["session_id"] == sid
    assert len(coaching["coding_recommendations"]) >= 1
    assert len(coaching["sql_recommendations"]) >= 1
    assert len(coaching["resource_recommendations"]) >= 1
    assert len(coaching["roadmap_task_suggestions"]) >= 1
    assert "self-paced" in coaching["progress_warning"].lower()

    # 4. Explicit Add to Roadmap creates a pending task (never marked complete automatically)
    first_task = coaching["roadmap_task_suggestions"][0]
    added_res = await client.post(
        f"/api/v1/interviews/sessions/{sid}/add-to-roadmap",
        headers=headers_a,
        json={
            "title": first_task["title"],
            "skill_slug": first_task["skill_slug"],
            "description": first_task["description"],
            "estimated_minutes": first_task["estimated_minutes"],
        },
    )
    assert added_res.status_code == 201
    added = added_res.json()
    assert added["task_status"] == "not_started"

    rm_detail = (
        await client.get(f"/api/v1/roadmaps/{added['roadmap_id']}", headers=headers_a)
    ).json()
    matching = [t for t in rm_detail["tasks"] if t["id"] == added["task_id"]]
    assert len(matching) == 1
    assert matching[0]["status"] == "not_started"
    assert matching[0]["task_type"] == "interview_prep"

    # 5. Active assessment session hides coaching hints (403 Forbidden)
    assess = (
        await client.post(
            "/api/v1/interviews/sessions",
            headers=headers_a,
            json={
                "interview_type": "technical",
                "mode": "text",
                "session_mode": "assessment",
                "question_count": 2,
                "target_role": "Backend Engineer",
            },
        )
    ).json()
    await client.post(f"/api/v1/interviews/sessions/{assess['id']}/start", headers=headers_a)
    locked_coach = await client.get(
        f"/api/v1/interviews/sessions/{assess['id']}/coaching", headers=headers_a
    )
    assert locked_coach.status_code == 403

    # 6. Strict IDOR protection across users
    for url_method, url_path, payload in [
        ("get", f"/api/v1/interviews/sessions/{sid}/coaching", None),
        ("post", f"/api/v1/interviews/sessions/{sid}/confidence", {"confidence": 3}),
        (
            "post",
            f"/api/v1/interviews/sessions/{sid}/add-to-roadmap",
            {"title": "Unauthorized Task", "skill_slug": "sql"},
        ),
    ]:
        if url_method == "get":
            r = await client.get(url_path, headers=headers_b)
        else:
            r = await client.post(url_path, headers=headers_b, json=payload)
        assert r.status_code == 404

    user_b_analytics = (await client.get("/api/v1/interviews/analytics", headers=headers_b)).json()
    assert user_b_analytics["total_sessions"] == 0
    assert user_b_analytics["technical_readiness_est"] == 0.0
