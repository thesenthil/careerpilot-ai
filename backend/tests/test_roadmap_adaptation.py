"""Tests for Phase 4G Adaptive Roadmap Engine, Approval Gate, Progress Summary & Export."""

from __future__ import annotations

from httpx import AsyncClient
from tests.test_github_analyzer import _register


async def test_adaptive_triggers_approval_gate_preservation_export_and_idor(
    client: AsyncClient,
) -> None:
    headers_a = await _register(client, "adapt-a@example.com")
    headers_b = await _register(client, "adapt-b@example.com")

    # 1. Create initial 30-day roadmap for user A
    rm_res = await client.post(
        "/api/v1/roadmaps",
        headers=headers_a,
        json={
            "target_role": "Backend Software Engineer",
            "learning_mode": "fresher",
            "duration_days": 30,
            "daily_minutes": 90,
            "weekly_days": 5,
            "use_ai": False,
        },
    )
    assert rm_res.status_code == 201, rm_res.text
    rm = rm_res.json()
    roadmap_id = rm["id"]
    assert len(rm["tasks"]) >= 4

    # 2. Complete task 0, mark task 1 overdue & skipped, mark task 2 challenging
    completed_task = rm["tasks"][0]
    skipped_task = rm["tasks"][1]
    challenging_task = rm["tasks"][2]

    r1 = await client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/tasks/{completed_task['id']}",
        headers=headers_a,
        json={"status": "completed", "actual_minutes": 45, "study_notes": "Done cleanly"},
    )
    assert r1.status_code == 200

    r2 = await client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/tasks/{skipped_task['id']}",
        headers=headers_a,
        json={"status": "skipped", "scheduled_date": "2020-01-01"},
    )
    assert r2.status_code == 200

    r3 = await client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/tasks/{challenging_task['id']}",
        headers=headers_a,
        json={"difficulty_feedback": "challenging"},
    )
    assert r3.status_code == 200

    # Add a newer gap report targeting Kubernetes + Terraform to trigger new-gap detection
    gap_res = await client.post(
        "/api/v1/skills/gap-analysis",
        headers=headers_a,
        json={
            "target_role": "DevOps Platform Engineer",
            "learning_mode": "fresher",
            "custom_target_skills": ["Kubernetes", "CI/CD Pipelines", "Docker"],
            "use_ai": False,
        },
    )
    assert gap_res.status_code == 201

    # 3. Check adaptive recommendation: must detect triggers and require explicit approval
    check_res = await client.get(
        f"/api/v1/roadmaps/{roadmap_id}/adaptation-check",
        headers=headers_a,
    )
    assert check_res.status_code == 200, check_res.text
    rec = check_res.json()
    assert rec["needs_adaptation"] is True
    assert rec["approval_required"] is True
    assert rec["completed_tasks_preserved"] == 1
    assert rec["missed_or_overdue_tasks"] >= 1
    assert rec["challenging_tasks"] == 1
    assert len(rec["reasons"]) >= 2

    # 4. Reject unapproved adaptation attempt cleanly (zero silent overwrite)
    unapproved = await client.post(
        f"/api/v1/roadmaps/{roadmap_id}/adapt",
        headers=headers_a,
        json={"approved": False, "reason": "Should fail"},
    )
    assert unapproved.status_code == 400

    # Verify version did NOT change
    still_v1 = await client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=headers_a)
    assert still_v1.status_code == 200
    assert still_v1.json()["current_version_number"] == 1

    # 5. Apply explicit user-approved adaptation -> version bumps to 2, completed task preserved
    approved_res = await client.post(
        f"/api/v1/roadmaps/{roadmap_id}/adapt",
        headers=headers_a,
        json={
            "approved": True,
            "daily_minutes": 75,
            "reason": "Adjust schedule after missed session & new target gap",
        },
    )
    assert approved_res.status_code == 200, approved_res.text
    adapted = approved_res.json()
    assert adapted["current_version_number"] == 2
    assert len(adapted["adaptation_notes_json"]) == 1
    assert any(
        t["id"] == completed_task["id"] and t["status"] == "completed" for t in adapted["tasks"]
    )

    # 6. Export Markdown checklist & check Progress Summary
    exp_res = await client.get(f"/api/v1/roadmaps/{roadmap_id}/export", headers=headers_a)
    assert exp_res.status_code == 200
    assert "text/markdown" in exp_res.headers["content-type"]
    md_text = exp_res.text
    assert "[x]" in md_text
    assert "does not automatically constitute verified" in md_text.lower()

    prog_res = await client.get("/api/v1/roadmaps/progress/summary", headers=headers_a)
    assert prog_res.status_code == 200, prog_res.text
    prog = prog_res.json()
    assert prog["total_roadmaps"] == 1
    assert prog["completed_tasks"] == 1
    assert prog["total_logged_minutes"] >= 45
    assert any(ev["event_type"] == "roadmap_adapted" for ev in prog["recent_events"])

    # 7. Cross-user IDOR isolation on all Phase 4G endpoints
    assert (
        await client.get(f"/api/v1/roadmaps/{roadmap_id}/adaptation-check", headers=headers_b)
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/roadmaps/{roadmap_id}/adapt",
            headers=headers_b,
            json={"approved": True, "reason": "IDOR probe"},
        )
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/roadmaps/{roadmap_id}/export", headers=headers_b)
    ).status_code == 404
