"""Tests for Phase 3B: Real Job Discovery, Deduplication, Caching, and India/Fresher Priority."""

from __future__ import annotations

import uuid
from unittest.mock import patch

import httpx
from app.adapters.jobs.discovery import (
    _MEMORY_JOB_CACHE,
    ArbeitnowAdapter,
    GreenhouseBoardAdapter,
    LeverBoardAdapter,
    RemotiveAdapter,
    discover_real_jobs,
)
from httpx import AsyncClient


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": "Discovery Tester"},
    )
    assert reg.status_code == 201
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


async def test_adapters_normalize_deduplicate_prioritize_and_handle_failures() -> None:
    _MEMORY_JOB_CACHE.clear()

    def _mock_transport(req: httpx.Request) -> httpx.Response:
        url = str(req.url)
        if "remotive.com" in url:
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {
                            "id": 101,
                            "title": "Senior Go Platform Engineer",
                            "company_name": "EuroRemote",
                            "candidate_required_location": "Europe Only",
                            "job_type": "full_time",
                            "publication_date": "2026-11-28T10:00:00Z",
                            "url": "https://remotive.com/jobs/101",
                            "description": "<p>Requires 5+ years Go experience in EU timezone.</p>",
                            "tags": ["Go"],
                        },
                        {
                            "id": 102,
                            "title": "Backend Software Intern (Python)",
                            "company_name": "RemoteCo India",
                            "candidate_required_location": "India / Anywhere",
                            "job_type": "internship",
                            "publication_date": "2026-12-01T10:00:00Z",
                            "url": "https://remotive.com/jobs/102",
                            "description": "<p>Python and FastAPI internship for freshers.</p>",
                            "tags": ["Python", "FastAPI"],
                        },
                    ]
                },
            )
        if "arbeitnow.com" in url:
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "slug": "dup-102",
                            "title": "Backend Software Intern (Python)",
                            "company_name": "RemoteCo India",
                            "location": "Remote, India",
                            "remote": True,
                            "created_at": 1796112000,
                            "url": "https://arbeitnow.com/jobs/dup-102",
                            "description": "Duplicate posting across feeds.",
                            "tags": ["Python"],
                        }
                    ]
                },
            )
        if "boards-api.greenhouse.io" in url:
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {
                            "id": 9901,
                            "title": "Software Engineer, New Grad",
                            "location": {"name": "Bengaluru, India"},
                            "absolute_url": "https://boards.greenhouse.io/stripe/jobs/9901",
                            "updated_at": "2026-12-01T08:00:00Z",
                            "content": "<p>Build resilient APIs with Python & PostgreSQL.</p>",
                        }
                    ]
                },
            )
        if "api.lever.co" in url:
            # Simulate Lever 503 failure -> handled cleanly without breaking other providers
            return httpx.Response(503)
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(_mock_transport)) as hc:
        jobs, statuses = await discover_real_jobs(
            sources=["remotive", "arbeitnow", "greenhouse", "lever"],
            greenhouse_boards=["stripe"],
            lever_boards=["palantir"],
            redis_url="memory://",
            client=hc,
        )

    # Deduplication kept only 1 "Backend Software Intern (Python) @ RemoteCo India" -> total 3
    assert len(jobs) == 3
    # India + Fresher prioritized ahead of Senior Europe-only
    assert jobs[-1].title == "Senior Go Platform Engineer"
    assert any(j.is_india_friendly and j.is_fresher_friendly for j in jobs)

    # Provider statuses reflect honest mixed success & unavailable states
    by_prov = {s.provider: s for s in statuses}
    assert by_prov["remotive"].status == "ok"
    assert by_prov["greenhouse:stripe"].status == "ok"
    assert by_prov["lever:palantir"].status == "unavailable"

    # Verify cache hit avoids hitting failing HTTP when queried again cleanly
    rem = RemotiveAdapter(redis_url="memory://")
    fail_client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    cached_jobs, cached_st = await rem.fetch_jobs(query="", client=fail_client)
    assert cached_st.status == "cached"
    assert len(cached_jobs) == 2

    # Explicitly reference other adapter constructors
    assert ArbeitnowAdapter(redis_url="memory://").name == "arbeitnow"
    gh_adapter = GreenhouseBoardAdapter(board_token="stripe", redis_url="memory://")
    assert gh_adapter.name == "greenhouse:stripe"
    assert LeverBoardAdapter(site="palantir", redis_url="memory://").name == "lever:palantir"


async def test_jobs_discover_and_ingest_endpoints(client: AsyncClient) -> None:
    headers = await _register(client, f"disc-{uuid.uuid4().hex[:6]}@example.com")

    conn_res = await client.get("/api/v1/jobs/connectors", headers=headers)
    assert conn_res.status_code == 200
    ids = {c["id"] for c in conn_res.json()["connectors"]}
    assert {"remotive", "arbeitnow", "greenhouse", "lever"}.issubset(ids)

    mock_json = {
        "results": [],
        "total_count": 0,
        "persisted_count": 0,
        "provider_statuses": [],
    }
    del mock_json

    async def _fake_discover(**kwargs: object) -> tuple[list[object], list[object]]:
        from datetime import UTC, datetime

        from app.adapters.jobs.discovery import DiscoveredJobDTO, ProviderFetchStatus

        return (
            [
                DiscoveredJobDTO(
                    source="greenhouse",
                    source_attribution="Greenhouse (stripe)",
                    external_id="gh-777",
                    dedupe_hash="hash-777",
                    title="Backend Engineer, Intern",
                    company="Stripe",
                    location="Bengaluru, India",
                    work_mode="hybrid",
                    employment_type="internship",
                    experience_level="student",
                    is_india_friendly=True,
                    is_fresher_friendly=True,
                    description="Required: Python, FastAPI, PostgreSQL. Bengaluru office.",
                    apply_url="https://boards.greenhouse.io/stripe/jobs/777",
                    source_url="https://boards.greenhouse.io/stripe/jobs/777",
                    posted_at=datetime(2026, 12, 1, tzinfo=UTC),
                    freshness_label="Posted today",
                    tags=["Python"],
                )
            ],
            [ProviderFetchStatus(provider="greenhouse:stripe", status="ok", count=1)],
        )

    with patch("app.modules.jobs.service.discover_real_jobs", side_effect=_fake_discover):
        disc_res = await client.post(
            "/api/v1/jobs/discover",
            headers=headers,
            json={"query": "Python", "india_only": True, "save_top_n": 1},
        )
    assert disc_res.status_code == 200
    body = disc_res.json()
    assert body["total_count"] == 1
    assert body["persisted_count"] == 1
    assert body["results"][0]["source_attribution"] == "Greenhouse (stripe)"

    # Persisted job now appears in /api/v1/jobs list with auto-decoded skills
    saved_jobs = await client.get("/api/v1/jobs", headers=headers)
    assert saved_jobs.status_code == 200
    assert len(saved_jobs.json()) == 1
    detail = await client.get(f"/api/v1/jobs/{saved_jobs.json()[0]['id']}", headers=headers)
    assert "Python" in detail.json()["decoding"]["required_skills"]
