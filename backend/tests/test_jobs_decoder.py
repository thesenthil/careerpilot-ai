"""Tests for Phase 3A: Manual Job Ingestion, JD Decoder, SSRF URL Safety, AI Decode & IDOR."""

from __future__ import annotations

import json
import uuid
from unittest.mock import patch

import httpx
import pytest
from app.adapters.jobs.url_importer import (
    UnsafeURLError,
    fetch_and_extract_job_url,
    parse_job_html,
    validate_safe_public_url,
)
from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.rate_limiter import AIRateLimiter
from app.api.v1 import jobs as jobs_api
from app.core.config import Settings
from httpx import AsyncClient
from pydantic import BaseModel


class _FakeJDAIDecoder:
    is_external = True

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: str,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        del system_prompt, user_prompt, schema, tier, timeout_seconds
        payload = {
            "seniority_label": "fresher",
            "eligibility_summary": "Ideal for B.Tech 2025/2026 graduates & Python backend interns.",
            "must_have_skills": ["Python", "FastAPI"],
            "nice_to_have_skills": ["Docker"],
            "responsibilities": ["Develop scalable FastAPI backend endpoints."],
            "terminology_explained": [
                {
                    "term": "CI/CD",
                    "plain_english": "Automated test and deployment checks on pull requests.",
                    "evidence_quote": "Maintain CI/CD pipelines",
                }
            ],
            "interview_topics": ["REST API design", "SQL indexing & transactions"],
            "red_flags": [],
        }
        return ProviderRawResponse(
            text=json.dumps(payload),
            model="gemini-3.5-flash-lite",
            provider="gemini",
            prompt_tokens=150,
            completion_tokens=90,
            total_tokens=240,
        )


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": "JD Tester"},
    )
    assert reg.status_code == 201
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


def test_ssrf_blocks_localhost_private_and_metadata_urls() -> None:
    blocked = [
        "http://localhost:8000/secret",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "http://192.168.1.10/api",
        "ftp://example.com/file",
        "https://user:pass@example.com/job",
        "http://metadata.google.internal/computeMetadata/v1/",
    ]
    for url in blocked:
        with pytest.raises(UnsafeURLError):
            validate_safe_public_url(url)


async def test_ssrf_blocks_redirect_to_loopback_and_parses_jsonld() -> None:
    html_sample = """
    <html><head>
    <script type="application/ld+json">
    {"@type":"JobPosting","title":"Backend Intern (Python)",
    "hiringOrganization":{"name":"FinPay India"},
    "jobLocation":{"address":{"addressLocality":"Bengaluru","addressCountry":"India"}},
    "description":"<p>Build FastAPI microservices. Stipend ₹35,000/month. B.Tech welcome.</p>"}
    </script></head><body><h1>Ignored H1</h1></body></html>
    """
    parsed = parse_job_html(html_sample, source_url="https://careers.finpay.example/jobs/1")
    assert parsed.title == "Backend Intern (Python)"
    assert parsed.company == "FinPay India"
    assert "Bengaluru" in parsed.location
    assert "Stipend" in parsed.description

    def _mock_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "http://127.0.0.1:8000/internal"})

    transport = httpx.MockTransport(_mock_handler)
    async with httpx.AsyncClient(transport=transport, follow_redirects=False) as hc:
        with patch(
            "app.adapters.jobs.url_importer.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
        ):
            with pytest.raises(UnsafeURLError, match="private|loopback|blocked"):
                await fetch_and_extract_job_url("https://example.com/jobs/redirect", client=hc)


async def test_manual_job_decode_consent_ssrf_endpoint_and_idor(
    client: AsyncClient, test_settings: Settings
) -> None:
    headers_a = await _register(client, f"job-a-{uuid.uuid4().hex[:6]}@example.com")
    headers_b = await _register(client, f"job-b-{uuid.uuid4().hex[:6]}@example.com")

    jd_no_salary = (
        "Required Qualifications:\n"
        "- Hands-on Python, FastAPI, PostgreSQL, and CI/CD.\n"
        "- Open to freshers / B.Tech 2025 graduates in Bengaluru or Remote India.\n"
        "Preferred:\n"
        "- Familiarity with Docker containers.\n"
        "- Maintain CI/CD pipelines for backend services.\n"
    )
    create_res = await client.post(
        "/api/v1/jobs",
        headers=headers_a,
        json={
            "title": "Software Engineer Intern",
            "company": "PayStream India",
            "location": "Bengaluru, India (Remote)",
            "work_mode": "remote",
            "employment_type": "internship",
            "raw_description": jd_no_salary,
        },
    )
    assert create_res.status_code == 201
    job = create_res.json()
    job_id = job["id"]
    assert job["is_india_friendly"] is True
    assert job["is_fresher_friendly"] is True
    dec = job["decoding"]
    assert dec is not None
    assert "Python" in dec["required_skills"]
    assert "FastAPI" in dec["required_skills"]
    assert "Docker" in dec["preferred_skills"]
    assert dec["salary_info"] == "Not disclosed in posting"
    assert len(dec["terminology_explained"]) >= 1
    assert len(dec["interview_topics"]) >= 1

    # SSRF endpoint check rejects local metadata URL with HTTP 400
    ssrf_res = await client.post(
        "/api/v1/jobs/import-url",
        headers=headers_a,
        json={"url": "http://169.254.169.254/latest/meta-data/"},
    )
    assert ssrf_res.status_code == 400

    # AI decode enrichment with consent check + mocked gateway
    transport_app = client._transport.app  # type: ignore[attr-defined]
    fake_gw = AIGateway(
        test_settings,
        provider=_FakeJDAIDecoder(),
        rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=20),
    )
    transport_app.dependency_overrides[jobs_api.get_ai_gateway] = lambda: fake_gw
    try:
        # Revoke consent first -> deterministic only
        await client.put(
            "/api/v1/privacy/consents",
            headers=headers_a,
            json={"consent_type": "ai_processing", "granted": False},
        )
        no_con = await client.post(
            f"/api/v1/jobs/{job_id}/decode", headers=headers_a, json={"use_ai": True}
        )
        assert no_con.status_code == 200
        assert no_con.json()["decode_method"] == "deterministic"

        # Enable consent -> hybrid AI decode
        await client.put(
            "/api/v1/privacy/consents",
            headers=headers_a,
            json={"consent_type": "ai_processing", "granted": True},
        )
        ai_dec = await client.post(
            f"/api/v1/jobs/{job_id}/decode", headers=headers_a, json={"use_ai": True}
        )
        assert ai_dec.status_code == 200
        assert ai_dec.json()["decode_method"] == "hybrid_ai"
        assert ai_dec.json()["salary_info"] == "Not disclosed in posting"
    finally:
        transport_app.dependency_overrides.pop(jobs_api.get_ai_gateway, None)

    # IDOR check: User B gets 404
    assert (await client.get(f"/api/v1/jobs/{job_id}", headers=headers_b)).status_code == 404
    assert (await client.delete(f"/api/v1/jobs/{job_id}", headers=headers_b)).status_code == 404
