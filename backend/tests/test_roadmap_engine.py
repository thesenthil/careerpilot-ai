"""Tests for Phase 4D Personalized Learning Roadmap Engine: prerequisites, budgets & versions."""

from __future__ import annotations

from httpx import AsyncClient
from tests.test_github_analyzer import _register


async def test_roadmap_prerequisites_time_budget_completion_and_idor(client: AsyncClient) -> None:
    headers_a = await _register(client, "roadmap-a@example.com")
    headers_b = await _register(client, "roadmap-b@example.com")

    # 1. Profile + Skill Gap targeting Kubernetes & FastAPI (tests prerequisite ordering)
    prof = await client.post(
        "/api/v1/profiles",
        headers=headers_a,
        json={"name": "Campus Student", "headline": "CS Final Year", "experience_level": "student"},
    )
    assert prof.status_code == 201
    profile_id = prof.json()["id"]

    gap_res = await client.post(
        "/api/v1/skills/gap-analysis",
        headers=headers_a,
        json={
            "target_role": "Backend Software Engineer",
            "learning_mode": "campus_placement",
            "profile_id": profile_id,
            "custom_target_skills": ["Kubernetes", "FastAPI"],
            "use_ai": False,
        },
    )
    assert gap_res.status_code == 201
    gap_id = gap_res.json()["id"]

    # 2. Generate 7-day crash plan with strict 60m x 5d budget (5 total hours = 300 mins)
    rm_res = await client.post(
        "/api/v1/roadmaps",
        headers=headers_a,
        json={
            "target_role": "Backend Software Engineer",
            "learning_mode": "campus_placement",
            "profile_id": profile_id,
            "skill_gap_report_id": gap_id,
            "duration_days": 7,
            "daily_minutes": 60,
            "weekly_days": 5,
            "preferred_format": "balanced",
            "budget_preference": "free_only",
            "focus_tracks": ["dsa", "aptitude", "hr_interview"],
            "use_ai": False,
        },
    )
    assert rm_res.status_code == 201, rm_res.text
    rm = rm_res.json()
    assert rm["duration_days"] == 7
    assert rm["current_version_number"] == 1
    assert len(rm["versions"]) == 1
    assert "does not automatically constitute verified" in rm["progress_disclaimer"].lower()

    # Budget constraint strictly respected: assigned_minutes <= total_budget_minutes (300)
    total_assigned = sum(t["estimated_minutes"] for t in rm["tasks"])
    assert total_assigned <= 5 * 60

    # Prerequisite ordering check on a 60-day full plan: Linux & Docker come before Kubernetes
    long_res = await client.post(
        "/api/v1/roadmaps",
        headers=headers_a,
        json={
            "target_role": "DevOps / Cloud Engineer",
            "learning_mode": "fresher",
            "profile_id": profile_id,
            "duration_days": 60,
            "daily_minutes": 90,
            "weekly_days": 5,
            "use_ai": False,
        },
    )
    assert long_res.status_code == 201
    long_rm = long_res.json()
    slug_order = [t["skill_slug"] for t in long_rm["tasks"] if t["task_type"] == "study"]
    assert "linux" in slug_order and "docker" in slug_order and "kubernetes" in slug_order
    assert slug_order.index("linux") < slug_order.index("docker") < slug_order.index("kubernetes")

    # 3. Complete first task + add notes + reschedule second task
    first_task = long_rm["tasks"][0]
    upd_task = await client.patch(
        f"/api/v1/roadmaps/{long_rm['id']}/tasks/{first_task['id']}",
        headers=headers_a,
        json={
            "status": "completed",
            "actual_minutes": 75,
            "difficulty_feedback": "balanced",
            "study_notes": "Finished Linux commands & file permissions drill.",
        },
    )
    assert upd_task.status_code == 200
    assert upd_task.json()["status"] == "completed"
    assert upd_task.json()["completed_at"] is not None

    # 4. Regenerate future plan -> preserves completed task & creates v2
    regen = await client.post(
        f"/api/v1/roadmaps/{long_rm['id']}/regenerate",
        headers=headers_a,
        json={"daily_minutes": 120, "change_reason": "Increased daily budget", "use_ai": False},
    )
    assert regen.status_code == 200
    regen_data = regen.json()
    assert regen_data["current_version_number"] == 2
    assert len(regen_data["versions"]) == 2
    assert any(
        t["id"] == first_task["id"] and t["status"] == "completed"
        for t in regen_data["tasks"]
    )

    # 5. Pause/resume & strict IDOR 404 checks
    paused = await client.patch(
        f"/api/v1/roadmaps/{long_rm['id']}",
        headers=headers_a,
        json={"status": "paused"},
    )
    assert paused.status_code == 200 and paused.json()["status"] == "paused"

    assert (
        await client.get(f"/api/v1/roadmaps/{long_rm['id']}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/roadmaps/{long_rm['id']}/tasks/{first_task['id']}",
            headers=headers_b,
            json={"status": "skipped"},
        )
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/roadmaps/{long_rm['id']}", headers=headers_b)
    ).status_code == 404
