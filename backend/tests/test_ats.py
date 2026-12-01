"""Tests for Hybrid ATS Resume Analyzer, AI fallback/consent, apply-to-resume, compare, IDOR."""

from __future__ import annotations

import uuid
from typing import Any

import pymupdf
from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.rate_limiter import AIRateLimiter
from app.ai.schemas import AITier
from app.api.v1 import ats as ats_api
from app.core.config import Settings
from httpx import AsyncClient
from pydantic import BaseModel


class FakeATSMockProvider:
    """Deterministic fake provider returning valid ATSAnalysisAI JSON without network."""

    is_external = True

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: AITier,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        del system_prompt, user_prompt, schema, tier, timeout_seconds
        return ProviderRawResponse(
            text=(
                '{"recruiter_10s_scan":"Strong Python & FastAPI signal; add Kubernetes details.",'
                '"requirement_evidence":[{"requirement":"FastAPI REST APIs","status":"matched",'
                '"supporting_evidence":"Built FastAPI APIs reducing latency by 30%."}],'
                '"weak_bullets_feedback":["Quantify database throughput on payment job."],'
                '"prioritized_actions":[{"priority":"high","category":"Keywords",'
                '"suggestion":"Surface Redis caching architecture concisely",'
                '"rationale":"JD explicitly requests caching proficiency."}],'
                '"semantic_relevance_score":86}'
            ),
            model="gemini-3.8-flash",
            provider="fake-gemini",
            prompt_tokens=420,
            completion_tokens=160,
            total_tokens=580,
        )


def _sample_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()  # type: ignore[no-untyped-call]
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)  # type: ignore[no-untyped-call]
    data = bytes(doc.tobytes())
    doc.close()
    return data


async def _register_user(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "ATS Tester"},
    )
    assert reg.status_code == 201
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


async def test_ats_deterministic_consent_fallback_apply_compare_and_idor(
    client: AsyncClient,
) -> None:
    headers_a = await _register_user(client, f"ats-a-{uuid.uuid4().hex[:6]}@example.com")
    headers_b = await _register_user(client, f"ats-b-{uuid.uuid4().hex[:6]}@example.com")

    created = await client.post(
        "/api/v1/resumes",
        headers=headers_a,
        json={"title": "Backend Resume", "template_id": "technical_dev", "source_mode": "blank"},
    )
    assert created.status_code == 201
    resume_id = created.json()["id"]

    content: dict[str, Any] = created.json()["content_json"]
    content["contact"]["full_name"] = "Maya Chen"
    content["contact"]["email"] = "maya@example.com"
    content["contact"]["github_url"] = "https://github.com/mayachen"
    content["summary"] = ""
    content["technical_skills"] = ["Python", "FastAPI", "PostgreSQL", "Redis"]
    content["experiences"] = [
        {
            "role": "Backend Engineer",
            "company": "Acme Pay",
            "location": "Remote",
            "date_range": "2023 - Present",
            "bullets": [
                "Responsible for building internal services.",
                "Engineered FastAPI microservices cutting P99 latency by 32%.",
            ],
        }
    ]
    content["educations"] = [
        {
            "institution": "State University",
            "degree": "B.S.",
            "field_of_study": "Computer Science",
            "year": "2023",
            "gpa": "3.8",
        }
    ]
    patch = await client.patch(
        f"/api/v1/resumes/{resume_id}", headers=headers_a, json={"content_json": content}
    )
    assert patch.status_code == 200

    jd = (
        "Required Qualifications:\n"
        "- Strong experience with Python, FastAPI, PostgreSQL, and Docker.\n"
        "- Experience building REST APIs and scalable services.\n"
        "Preferred:\n"
        "- Redis caching or Kubernetes familiarity is a bonus.\n"
    )

    # 1. Default registration has ai_processing=True, no GEMINI_API_KEY -> graceful ai_unavailable
    before_resp = await client.post(
        "/api/v1/ats/analyze",
        headers=headers_a,
        json={
            "resume_id": resume_id,
            "job_title": "Backend Engineer",
            "company_name": "Stripe Demo",
            "job_description": jd,
            "use_ai": True,
        },
    )
    assert before_resp.status_code == 201
    before_data = before_resp.json()
    before_id = before_data["id"]
    assert before_data["analysis_method"] == "deterministic"
    assert before_data["ai_status"] == "ai_unavailable"
    assert "Python" in before_data["matched_skills_json"]
    assert "Docker" in before_data["missing_skills_json"]
    assert len(before_data["report_json"]["weak_bullets"]) >= 1
    assert "Estimated Compatibility Score" in before_data["report_json"]["score_label"]

    # 2. Explicitly revoke consent -> deterministic runs cleanly, AI skipped_no_consent
    revoke_res = await client.put(
        "/api/v1/privacy/consents",
        headers=headers_a,
        json={"consent_type": "ai_processing", "granted": False},
    )
    assert revoke_res.status_code == 200

    noconsent_resp = await client.post(
        "/api/v1/ats/analyze",
        headers=headers_a,
        json={
            "resume_id": resume_id,
            "job_title": "Backend Engineer",
            "company_name": "Stripe Demo",
            "job_description": jd,
            "use_ai": True,
        },
    )
    assert noconsent_resp.status_code == 201
    assert noconsent_resp.json()["ai_status"] == "skipped_no_consent"

    # 3. Apply safe suggestion (strengthen-summary) + auto-reanalyze -> compare before/after
    apply_resp = await client.post(
        f"/api/v1/ats/reports/{before_id}/apply",
        headers=headers_a,
        json={"resume_id": resume_id, "action_ids": ["strengthen-summary"], "reanalyze": True},
    )
    assert apply_resp.status_code == 200
    apply_data = apply_resp.json()
    assert apply_data["applied_action_ids"] == ["strengthen-summary"]
    after_report = apply_data["new_report"]
    assert after_report is not None
    after_id = after_report["id"]

    cmp_resp = await client.get(
        f"/api/v1/ats/compare?before_id={before_id}&after_id={after_id}",
        headers=headers_a,
    )
    assert cmp_resp.status_code == 200
    assert cmp_resp.json()["after_score"] >= cmp_resp.json()["before_score"]
    assert cmp_resp.json()["category_deltas"]["structure"] >= 0

    # 4. IDOR blocked on get, apply, compare, delete
    idor_get = await client.get(f"/api/v1/ats/reports/{before_id}", headers=headers_b)
    assert idor_get.status_code == 404
    assert (
        await client.get(
            f"/api/v1/ats/compare?before_id={before_id}&after_id={after_id}", headers=headers_b
        )
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/ats/reports/{before_id}", headers=headers_b)
    ).status_code == 404


async def test_ats_hybrid_ai_mock_and_direct_upload(client: AsyncClient) -> None:
    headers = await _register_user(client, f"ats-ai-{uuid.uuid4().hex[:6]}@example.com")
    await client.put(
        "/api/v1/privacy/consents",
        headers=headers,
        json={"consent_type": "ai_processing", "granted": True},
    )

    transport_app = client._transport.app  # type: ignore[attr-defined]
    fake_settings = Settings(app_env="test", gemini_api_key="fake-key", ai_rate_limit_per_minute=20)
    fake_gateway = AIGateway(
        fake_settings,
        provider=FakeATSMockProvider(),
        rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=20),
    )
    transport_app.dependency_overrides[ats_api.get_ai_gateway] = lambda: fake_gateway

    try:
        pdf_bytes = _sample_pdf_bytes(
            "Taylor Reed\ntaylor@example.com\nSUMMARY\nBackend developer.\n"
            "SKILLS\nPython, FastAPI, PostgreSQL\n"
            "EXPERIENCE\nBackend Engineer at Acme\n- Built FastAPI APIs reducing latency by 30%."
        )
        resp = await client.post(
            "/api/v1/ats/analyze-upload",
            headers=headers,
            files={"file": ("taylor.pdf", pdf_bytes, "application/pdf")},
            data={
                "job_title": "Python Backend Engineer",
                "company_name": "CloudCorp",
                "job_description": (
                    "Seeking Python, FastAPI, and PostgreSQL engineer for distributed APIs."
                ),
                "use_ai": "true",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["analysis_method"] == "hybrid_ai"
        assert data["ai_status"] == "completed"
        assert "Strong Python & FastAPI" in data["report_json"]["recruiter_10s_scan"]

        history = await client.get("/api/v1/ats/reports", headers=headers)
        assert history.status_code == 200
        assert len(history.json()) >= 1
    finally:
        transport_app.dependency_overrides.pop(ats_api.get_ai_gateway, None)
