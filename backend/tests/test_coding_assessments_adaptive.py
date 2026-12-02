"""Tests for Phase 5F Timed Mock Assessments, Adaptive Practice & Coding Analytics."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from app.adapters.execution.gateway import ExecutionResult
from app.api.v1.coding import get_execution_gateway
from app.core.db import get_db_session
from app.modules.coding.models import AssessmentAttempt, ProblemTestCase
from app.modules.roadmap.models import LearningRoadmap
from app.modules.skills.models import SkillGapItem, SkillGapReport
from httpx import AsyncClient
from sqlalchemy import select
from tests.fakes_execution import FakeCodeExecutionGateway
from tests.test_github_analyzer import _register


async def test_timed_assessments_expiry_autosave_scoring_and_idor(client: AsyncClient) -> None:
    headers_a = await _register(client, "assess-a@example.com")
    headers_b = await _register(client, "assess-b@example.com")

    # 1. Pre-seeded assessments & zero readiness baseline before solving anything
    base_analytics = await client.get("/api/v1/coding/analytics", headers=headers_a)
    assert base_analytics.status_code == 200
    assert base_analytics.json()["overall_readiness"] == 0.0
    assert base_analytics.json()["total_problems_solved"] == 0
    assert "does not predict" in base_analytics.json()["formula_explanation"]

    list_res = await client.get("/api/v1/coding/assessments", headers=headers_a)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 3

    # 2. Custom assessment builder selects verified problems cleanly
    custom = await client.post(
        "/api/v1/coding/assessments",
        headers=headers_a,
        json={
            "title": "Arrays + Two Pointers Drill",
            "duration_minutes": 30,
            "problem_count": 2,
            "topics": ["arrays", "two_pointers"],
            "difficulties": ["easy"],
            "allow_ai_hints": False,
        },
    )
    assert custom.status_code == 201
    defn_id = custom.json()["id"]
    assert custom.json()["problem_count"] == 2
    assert custom.json()["allow_ai_hints"] is False

    # 3. Start attempt + autosave draft + IDOR protection
    start_res = await client.post(f"/api/v1/coding/assessments/{defn_id}/start", headers=headers_a)
    assert start_res.status_code == 200
    attempt = start_res.json()
    attempt_id = attempt["attempt_id"]
    pid1 = attempt["assigned_problem_ids"][0]
    assert attempt["status"] == "in_progress"
    assert attempt["remaining_seconds"] > 1500

    assert (
        await client.get(f"/api/v1/coding/assessments/attempts/{attempt_id}", headers=headers_b)
    ).status_code == 404

    save = await client.put(
        f"/api/v1/coding/assessments/attempts/{attempt_id}/autosave",
        headers=headers_a,
        json={"problem_id": pid1, "language": "python", "source_code": "# draft 1"},
    )
    assert save.status_code == 200
    assert save.json()["autosave_state_json"][f"{pid1}:python"] == "# draft 1"

    # 4. Submit 1 accepted problem inside assessment & finalize -> score = 50.0%
    fake_exec = FakeCodeExecutionGateway(
        canned_results=[
            ExecutionResult(
                status="accepted",
                stdout=t_out,
                stderr="",
                compile_output="",
                exit_code=0,
                runtime_ms=10.0,
                memory_kb=5000,
                worker_provider="fake",
            )
            for t_out in ["dummy"] * 5
        ]
    )
    app = client._transport.app  # type: ignore[attr-defined]
    # Fetch all test cases on pid1 cleanly for mocked judging verification
    p_det = (await client.get(f"/api/v1/coding/problems/{pid1}", headers=headers_a)).json()

    db_override = app.dependency_overrides[get_db_session]
    async for db_sess in db_override():
        tcs = list(
            (
                await db_sess.scalars(
                    select(ProblemTestCase)
                    .where(ProblemTestCase.problem_id == uuid.UUID(pid1))
                    .order_by(ProblemTestCase.sort_order.asc())
                )
            ).all()
        )
        expected_outputs = [t.expected_output for t in tcs]
        break
    assert len(expected_outputs) >= 5
    fake_exec = FakeCodeExecutionGateway(
        canned_results=[
            ExecutionResult(
                status="accepted",
                stdout=out,
                stderr="",
                compile_output="",
                exit_code=0,
                runtime_ms=10.0,
                memory_kb=5000,
                worker_provider="fake",
            )
            for out in expected_outputs
        ]
    )
    app.dependency_overrides[get_execution_gateway] = lambda: fake_exec
    try:
        sub = await client.post(
            f"/api/v1/coding/problems/{pid1}/submit",
            headers=headers_a,
            json={
                "language": "python",
                "source_code": "print('solved')",
                "assessment_attempt_id": attempt_id,
            },
        )
        assert sub.status_code == 201
        assert sub.json()["status"] == "accepted"

        fin = await client.post(
            f"/api/v1/coding/assessments/attempts/{attempt_id}/finalize",
            headers=headers_a,
        )
        assert fin.status_code == 200
        assert fin.json()["status"] == "submitted"
        assert fin.json()["score_pct"] == 50.0
        assert pid1 in fin.json()["accepted_problem_ids"]

        # 5. Server deadline bypass guard on second attempt
        start2 = await client.post(f"/api/v1/coding/assessments/{defn_id}/start", headers=headers_a)
        att2_id = start2.json()["attempt_id"]
        async for db_sess in db_override():
            row = await db_sess.scalar(
                select(AssessmentAttempt).where(AssessmentAttempt.id == uuid.UUID(att2_id))
            )
            assert row is not None
            row.expires_at = datetime.now(UTC) - timedelta(minutes=2)
            await db_sess.commit()
            break

        late_save = await client.put(
            f"/api/v1/coding/assessments/attempts/{att2_id}/autosave",
            headers=headers_a,
            json={"problem_id": pid1, "language": "python", "source_code": "late edit"},
        )
        assert late_save.status_code == 403
        exp_view = await client.get(
            f"/api/v1/coding/assessments/attempts/{att2_id}", headers=headers_a
        )
        assert exp_view.status_code == 200
        assert exp_view.json()["status"] == "expired"

        # 6. Anti-inflation analytics check + Adaptive Recommendations + Roadmap link
        after = (await client.get("/api/v1/coding/analytics", headers=headers_a)).json()
        assert after["total_problems_solved"] == 1
        # Solving 1 problem must NOT falsely inflate readiness across all 21 topics past 10%
        assert 0.0 < after["overall_readiness"] < 10.0
        assert after["assessments_completed"] == 2
        assert len(after["activity_heatmap"]) == 14

        # Seed a SkillGapReport + LearningRoadmap and verify Phase 4 -> Phase 5F integration
        me_id = uuid.UUID((await client.get("/api/v1/users/me", headers=headers_a)).json()["id"])
        async for db_sess in db_override():
            gap = SkillGapReport(
                user_id=me_id,
                target_role="Backend SWE",
                learning_mode="job_seeker",
            )
            db_sess.add(gap)
            await db_sess.flush()
            db_sess.add(
                SkillGapItem(
                    report_id=gap.id,
                    user_id=me_id,
                    skill_name="SQL",
                    canonical_slug="sql",
                    category="database",
                    evidence_status="missing",
                )
            )
            rm = LearningRoadmap(
                user_id=me_id,
                title="Phase 5 Prep Roadmap",
                target_role="Backend SWE",
                learning_mode="job_seeker",
            )
            db_sess.add(rm)
            await db_sess.commit()
            break

        recs = (
            await client.get("/api/v1/coding/adaptive-recommendations", headers=headers_a)
        ).json()
        assert len(recs["recommendations"]) >= 1
        assert "SQL" in recs["linked_skill_gaps"]

        added = await client.post(
            "/api/v1/coding/adaptive-recommendations/add-to-roadmap",
            headers=headers_a,
            json={
                "topic_slug": p_det["primary_topic_slug"],
                "title": "Practice Next Arrays Problem",
                "estimated_minutes": 45,
            },
        )
        assert added.status_code == 200
        assert added.json()["title"] == "Practice Next Arrays Problem"
    finally:
        app.dependency_overrides.pop(get_execution_gateway, None)
