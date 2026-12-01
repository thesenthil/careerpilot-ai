"""Tests for Phase 3E AI Application Copilot: 6 formats, Truth Guard, consent, versions, exports."""

from __future__ import annotations

import io
import json
import uuid

import docx
import pymupdf
from app.ai.gateway import AIGateway, ProviderRawResponse
from app.ai.schemas import AITier
from app.api.v1.copilot import get_ai_gateway
from app.core.config import Settings
from httpx import AsyncClient
from pydantic import BaseModel


class FakeCopilotProvider:
    """Offline mock AI provider that optionally injects unverified claims to test Truth Guard."""

    is_external = True

    def __init__(self, *, hallucinate: bool = False) -> None:
        self.called = False
        self.hallucinate = hallucinate

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: AITier,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        self.called = True
        if self.hallucinate:
            body = (
                "Dear Hiring Team,\n\n"
                "With my 12 years of architecting Kubernetes and Terraform clusters, "
                "I increased revenue by 450% using Python and PostgreSQL.\n\n"
                "Best,\nAarav"
            )
        else:
            body = (
                "Dear Hiring Team at Acme Labs,\n\n"
                "My verified experience building FastAPI and PostgreSQL APIs during my Backend "
                "Intern role at FinStack aligns with your Backend Engineer opening.\n\n"
                "Sincerely,\nAarav Sharma"
            )
        payload = {
            "subject_line": "Application: Backend Engineer — Aarav Sharma",
            "body_text": body,
            "used_evidence_facts": [
                "Experience (Backend Intern at FinStack)",
                "Verified Skills: Python, FastAPI, PostgreSQL",
            ],
            "missing_jd_requirements": ["Kubernetes"],
            "truth_warnings": [],
        }
        return ProviderRawResponse(
            text=json.dumps(payload),
            provider="gemini",
            model="gemini-3.5-flash-lite",
            prompt_tokens=150,
            completion_tokens=90,
            total_tokens=240,
        )


async def _register_with_profile_and_job(
    client: AsyncClient, *, email: str, ai_consent: bool = True
) -> tuple[dict[str, str], str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword!123", "full_name": "Aarav Sharma"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    consent = await client.put(
        "/api/v1/privacy/consents",
        headers=headers,
        json={"consent_type": "ai_processing", "granted": ai_consent},
    )
    assert consent.status_code == 200

    prof = await client.post(
        "/api/v1/profiles",
        headers=headers,
        json={
            "name": "Backend Profile",
            "headline": "Backend Engineer (Python & FastAPI)",
            "summary": "Computer science graduate building reliable REST APIs with FastAPI.",
            "experience_level": "fresher",
            "contact_json": {
                "full_name": "Aarav Sharma",
                "email": email,
                "location": "Bengaluru, India",
                "github_url": "https://github.com/aarav-dev",
            },
            "skills": [
                {"name": "Python", "skill_type": "technical", "category": "Backend"},
                {"name": "FastAPI", "skill_type": "technical", "category": "Backend"},
                {"name": "PostgreSQL", "skill_type": "technical", "category": "Data"},
            ],
            "experiences": [
                {
                    "role": "Backend Intern",
                    "company": "FinStack",
                    "entry_type": "internship",
                    "is_internship": True,
                    "bullets_md": (
                        "- Built FastAPI endpoints backed by PostgreSQL with pytest coverage."
                    ),
                }
            ],
            "projects": [
                {
                    "name": "API Telemetry Service",
                    "tech_stack": ["Python", "FastAPI", "Redis"],
                    "bullets_md": "- Designed async request logging service.",
                }
            ],
        },
    )
    assert prof.status_code == 201
    profile_id = prof.json()["id"]

    job = await client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "title": "Junior Backend Engineer",
            "company": "Acme Labs",
            "location": "Bengaluru, India",
            "work_mode": "hybrid",
            "employment_type": "full_time",
            "raw_description": (
                "Required skills: Python, FastAPI, PostgreSQL, Kubernetes. "
                "Build scalable APIs and write clean tests."
            ),
            "auto_decode": False,
        },
    )
    assert job.status_code == 201
    return headers, profile_id, job.json()["id"]


async def test_copilot_all_six_document_types_versions_and_exports(client: AsyncClient) -> None:
    headers, profile_id, job_id = await _register_with_profile_and_job(
        client, email="copilot-all@example.com", ai_consent=False
    )

    doc_types = [
        "cover_letter",
        "application_email",
        "recruiter_message",
        "linkedin_outreach",
        "referral_request",
        "follow_up_email",
    ]
    created_ids: list[str] = []
    for doc_type in doc_types:
        res = await client.post(
            "/api/v1/copilot/generate",
            headers=headers,
            json={
                "doc_type": doc_type,
                "tone": "warm" if doc_type == "linkedin_outreach" else "professional",
                "job_posting_id": job_id,
                "profile_id": profile_id,
                "use_ai": False,
            },
        )
        assert res.status_code == 201, res.text
        data = res.json()
        assert data["doc_type"] == doc_type
        assert data["generation_mode"] == "deterministic"
        assert "Acme Labs" in data["body_text"]
        assert "FinStack" in data["body_text"] or "Python" in data["body_text"]
        assert "Kubernetes" in data["missing_jd_requirements"]
        assert "never submits applications" in data["review_notice"].lower()
        created_ids.append(data["id"])

    # Edit first draft -> linear version 2
    edit_res = await client.patch(
        f"/api/v1/copilot/documents/{created_ids[0]}",
        headers=headers,
        json={
            "body_text": (
                "Dear Hiring Team at Acme Labs,\n\n"
                "Edited verified cover letter highlighting Python, FastAPI, and PostgreSQL.\n\n"
                "Sincerely,\nAarav Sharma"
            ),
            "save_as_new_version": True,
        },
    )
    assert edit_res.status_code == 200
    edited = edit_res.json()
    assert edited["version_number"] == 2
    assert edited["parent_document_id"] == created_ids[0]
    assert edited["root_document_id"] == created_ids[0]
    assert edited["generation_mode"] == "edited"

    vers_res = await client.get(
        f"/api/v1/copilot/documents/{edited['id']}/versions", headers=headers
    )
    assert vers_res.status_code == 200
    assert [v["version_number"] for v in vers_res.json()] == [2, 1]

    # Export DOCX and selectable-text PDF
    docx_res = await client.post(
        f"/api/v1/copilot/documents/{edited['id']}/export?format=docx", headers=headers
    )
    assert docx_res.status_code == 200
    parsed_docx = docx.Document(io.BytesIO(docx_res.content))
    docx_text = "\n".join(p.text for p in parsed_docx.paragraphs)
    assert "Aarav Sharma" in docx_text

    pdf_res = await client.post(
        f"/api/v1/copilot/documents/{edited['id']}/export?format=pdf", headers=headers
    )
    assert pdf_res.status_code == 200
    pdf_doc = pymupdf.open(stream=pdf_res.content, filetype="pdf")
    try:
        pdf_text = "\n".join(str(pdf_doc[i].get_text("text")) for i in range(pdf_doc.page_count))
        assert "FastAPI" in pdf_text
    finally:
        pdf_doc.close()


async def test_copilot_consent_enforcement_truth_guard_and_idor(
    client: AsyncClient, test_settings: Settings
) -> None:
    headers_no_consent, profile_id, job_id = await _register_with_profile_and_job(
        client, email="copilot-noconsent@example.com", ai_consent=False
    )

    fake_provider = FakeCopilotProvider(hallucinate=True)
    app_inst = client._transport.app  # type: ignore[attr-defined]
    app_inst.dependency_overrides[get_ai_gateway] = lambda: AIGateway(
        test_settings, provider=fake_provider
    )
    try:
        # 1. Consent OFF -> AI provider must NEVER be invoked; clean deterministic fallback + notice
        blocked_res = await client.post(
            "/api/v1/copilot/generate",
            headers=headers_no_consent,
            json={
                "doc_type": "cover_letter",
                "job_posting_id": job_id,
                "profile_id": profile_id,
                "use_ai": True,
            },
        )
        assert blocked_res.status_code == 201
        assert fake_provider.called is False
        assert blocked_res.json()["generation_mode"] == "deterministic"
        assert any("consent" in w.lower() for w in blocked_res.json()["truth_warnings_json"])

        # 2. Enable consent -> AI called -> Hallucinated claims caught by Truth Guard
        await client.put(
            "/api/v1/privacy/consents",
            headers=headers_no_consent,
            json={"consent_type": "ai_processing", "granted": True},
        )
        ai_res = await client.post(
            "/api/v1/copilot/generate",
            headers=headers_no_consent,
            json={
                "doc_type": "cover_letter",
                "job_posting_id": job_id,
                "profile_id": profile_id,
                "use_ai": True,
            },
        )
        assert ai_res.status_code == 201
        assert fake_provider.called is True
        ai_data = ai_res.json()
        assert ai_data["generation_mode"] == "gemini_ai"
        joined_warnings = " ".join(ai_data["truth_warnings_json"])
        assert "450%" in joined_warnings
        assert "Kubernetes" in joined_warnings or "Terraform" in joined_warnings

        # 3. IDOR check: user B gets 404 accessing user A's Copilot draft
        user_b_headers, _, _ = await _register_with_profile_and_job(
            client, email=f"other-{uuid.uuid4().hex[:6]}@example.com", ai_consent=False
        )
        get_other = await client.get(
            f"/api/v1/copilot/documents/{ai_data['id']}", headers=user_b_headers
        )
        assert get_other.status_code == 404
        del_other = await client.delete(
            f"/api/v1/copilot/documents/{ai_data['id']}", headers=user_b_headers
        )
        assert del_other.status_code == 404
    finally:
        app_inst.dependency_overrides.pop(get_ai_gateway, None)
