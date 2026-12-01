"""Tests for Phase 3C: Explainable Hybrid Job Matching, Embeddings, Compare, and IDOR."""

from __future__ import annotations

import uuid

from app.ai.embeddings import cosine_similarity, deterministic_hash_embedding
from httpx import AsyncClient


async def _register(client: AsyncClient, email: str) -> str:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": "Match Tester"},
    )
    assert reg.status_code == 201
    return str(reg.json()["access_token"])


def test_hash_embedding_cosine_orders_related_texts_higher() -> None:
    cand = deterministic_hash_embedding("Python FastAPI PostgreSQL REST backend engineer")
    rel = deterministic_hash_embedding("Backend engineer building FastAPI Python PostgreSQL APIs")
    unrel = deterministic_hash_embedding("Corporate hospitality pastry chef hotel management")
    assert len(cand) == 384
    assert cosine_similarity(cand, rel) > cosine_similarity(cand, unrel)


async def test_hybrid_job_match_recommendations_compare_and_idor(client: AsyncClient) -> None:
    token_a = await _register(client, f"match-a-{uuid.uuid4().hex[:6]}@example.com")
    token_b = await _register(client, f"match-b-{uuid.uuid4().hex[:6]}@example.com")
    ha = {"Authorization": f"Bearer {token_a}"}
    hb = {"Authorization": f"Bearer {token_b}"}

    # Populate User A's profile with Python, FastAPI, PostgreSQL + India/remote preferences
    profs = await client.get("/api/v1/profiles", headers=ha)
    pid = profs.json()[0]["id"]
    await client.patch(
        f"/api/v1/profiles/{pid}",
        headers=ha,
        json={
            "headline": "Backend Developer (Python & FastAPI)",
            "career_preferences_json": {
                "desired_locations": ["Bengaluru", "Remote"],
                "work_modes": ["remote", "hybrid"],
                "employment_types": ["internship", "full_time"],
            },
        },
    )
    for sk in ("Python", "FastAPI", "PostgreSQL"):
        await client.post(
            f"/api/v1/profiles/{pid}/skills",
            headers=ha,
            json={"name": sk, "skill_type": "technical"},
        )

    # Job 1: High match (Python, FastAPI, PostgreSQL, Bengaluru/Remote)
    j1 = (
        await client.post(
            "/api/v1/jobs",
            headers=ha,
            json={
                "title": "Junior Python Backend Engineer",
                "company": "FinStack India",
                "location": "Bengaluru, India",
                "work_mode": "remote",
                "employment_type": "full_time",
                "raw_description": (
                    "Required: Python, FastAPI, PostgreSQL. Build backend APIs in Bengaluru."
                ),
            },
        )
    ).json()["id"]

    # Job 2: Lower match (Java, Kubernetes, 5+ years)
    j2 = (
        await client.post(
            "/api/v1/jobs",
            headers=ha,
            json={
                "title": "Senior Infrastructure Architect",
                "company": "OldBank",
                "location": "Zurich",
                "work_mode": "onsite",
                "employment_type": "full_time",
                "raw_description": "Required: 5+ years experience with Java, Kubernetes, AWS.",
            },
        )
    ).json()["id"]

    # Match endpoint returns explainable breakdown + disclaimer
    m1 = await client.post(f"/api/v1/jobs/{j1}/match", headers=ha, json={"profile_id": pid})
    assert m1.status_code == 200
    m1_data = m1.json()
    assert "not a hiring probability" in m1_data["score_disclaimer"].lower()
    assert "Python" in m1_data["matched_requirements"]
    assert m1_data["skill_overlap_score"] == 100
    assert len(m1_data["evidence"]) >= 1

    # Recommendations rank Job 1 strictly above Job 2
    recs = await client.get(f"/api/v1/jobs/recommendations?profile_id={pid}", headers=ha)
    assert recs.status_code == 200
    rec_items = recs.json()
    assert len(rec_items) == 2
    assert rec_items[0]["job"]["id"] == j1
    top_score = rec_items[0]["match"]["compatibility_score"]
    low_score = rec_items[1]["match"]["compatibility_score"]
    assert top_score > low_score

    # Compare endpoint returns both jobs cleanly and blocks IDOR
    cmp_ok = await client.post(
        "/api/v1/jobs/compare", headers=ha, json={"job_ids": [j1, j2], "profile_id": pid}
    )
    assert cmp_ok.status_code == 200
    assert len(cmp_ok.json()) == 2

    cmp_idor = await client.post(
        "/api/v1/jobs/compare", headers=hb, json={"job_ids": [j1, j2]}
    )
    assert cmp_idor.status_code == 404
    assert (await client.post(f"/api/v1/jobs/{j1}/match", headers=hb, json={})).status_code == 404
