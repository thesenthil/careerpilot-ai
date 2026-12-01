"""Tests for Phase 3F Smart Application Tracker: stages, analytics, CSV formula safety, IDOR."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime, timedelta

from httpx import AsyncClient


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword!123", "full_name": "Riya Verma"},
    )
    assert reg.status_code == 201
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


async def test_application_pipeline_analytics_and_safe_csv(client: AsyncClient) -> None:
    headers = await _register(client, "tracker-pipeline@example.com")

    # Create a job posting and track it cleanly via job_posting_id
    job = await client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "title": "Software Engineer I",
            "company": "FinGrid India",
            "location": "Bengaluru, India",
            "raw_description": "Python, FastAPI, PostgreSQL backend engineering role.",
            "auto_decode": False,
        },
    )
    assert job.status_code == 201
    job_id = job.json()["id"]

    tracked = await client.post(
        "/api/v1/applications",
        headers=headers,
        json={"job_posting_id": job_id, "status": "saved"},
    )
    assert tracked.status_code == 201
    app_data = tracked.json()
    assert app_data["company_name"] == "FinGrid India"
    assert app_data["role_title"] == "Software Engineer I"
    assert len(app_data["status_history_json"]) == 1

    # Re-posting same job_posting_id is idempotent
    dup = await client.post(
        "/api/v1/applications",
        headers=headers,
        json={"job_posting_id": job_id, "status": "saved"},
    )
    assert dup.status_code == 201
    assert dup.json()["id"] == app_data["id"]

    # Move pipeline stages: saved -> tailoring -> applied -> interview
    for st in ("tailoring", "applied"):
        mv = await client.patch(
            f"/api/v1/applications/{app_data['id']}/status",
            headers=headers,
            json={"status": st, "note": f"Stage moved to {st}"},
        )
        assert mv.status_code == 200
        assert mv.json()["status"] == st

    future_interview = (datetime.now(UTC) + timedelta(days=3)).isoformat()
    future_followup = (datetime.now(UTC) + timedelta(days=5)).isoformat()
    mv_int = await client.patch(
        f"/api/v1/applications/{app_data['id']}/status",
        headers=headers,
        json={
            "status": "interview",
            "note": "Technical screen scheduled",
            "interview_at": future_interview,
            "follow_up_at": future_followup,
        },
    )
    assert mv_int.status_code == 200
    mv_data = mv_int.json()
    assert mv_data["applied_at"] is not None
    assert len(mv_data["status_history_json"]) == 4

    # Add a second manual application containing CSV formula injection string
    manual = await client.post(
        "/api/v1/applications",
        headers=headers,
        json={
            "company_name": "=CMD|' /C calc'!A0",
            "role_title": "+SUM(1,1) Developer",
            "status": "rejected",
            "notes": "@evil_formula_note",
        },
    )
    assert manual.status_code == 201

    analytics = await client.get("/api/v1/applications/analytics", headers=headers)
    assert analytics.status_code == 200
    a_json = analytics.json()
    assert a_json["total_applications"] == 2
    assert a_json["active_applications"] == 1
    assert a_json["upcoming_interviews"] == 1
    assert a_json["pending_follow_ups"] == 1
    assert a_json["interview_rate_pct"] == 50.0

    # Export CSV & verify formula injection protection
    csv_res = await client.get("/api/v1/applications/export.csv", headers=headers)
    assert csv_res.status_code == 200
    rows = list(csv.DictReader(io.StringIO(csv_res.text)))
    assert len(rows) == 2
    formula_row = next(r for r in rows if "CMD" in r["company_name"])
    assert formula_row["company_name"].startswith("'=")
    assert formula_row["role_title"].startswith("'+")
    assert formula_row["notes"].startswith("'@")

    # Copilot draft linked via job_posting_id reflects cleanly in Tracker document_count
    prof = await client.post(
        "/api/v1/profiles",
        headers=headers,
        json={"name": "SWE", "headline": "Backend SWE", "experience_level": "fresher"},
    )
    assert prof.status_code == 201
    draft = await client.post(
        "/api/v1/copilot/generate",
        headers=headers,
        json={"doc_type": "cover_letter", "job_posting_id": job_id, "use_ai": False},
    )
    assert draft.status_code == 201
    listed_apps = await client.get("/api/v1/applications", headers=headers)
    assert listed_apps.status_code == 200
    tracked_row = next(a for a in listed_apps.json() if a["id"] == app_data["id"])
    assert tracked_row["document_count"] == 1


async def test_application_tracker_idor_isolation(client: AsyncClient) -> None:
    headers_a = await _register(client, "tracker-a@example.com")
    headers_b = await _register(client, "tracker-b@example.com")

    created = await client.post(
        "/api/v1/applications",
        headers=headers_a,
        json={"company_name": "Acme Corp", "role_title": "ML Intern"},
    )
    assert created.status_code == 201
    app_id = created.json()["id"]

    assert (
        await client.get(f"/api/v1/applications/{app_id}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/applications/{app_id}/status",
            headers=headers_b,
            json={"status": "offer"},
        )
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/applications/{app_id}", headers=headers_b)
    ).status_code == 404
