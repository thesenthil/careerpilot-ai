"""Tests for single-source PDF & DOCX export, PyMuPDF parity checks, and IDOR protection."""

from __future__ import annotations

import io
import uuid
from typing import Any

import docx
import pymupdf
from app.adapters.documents.exporter import (
    render_resume_docx,
    render_resume_pdf,
    verify_export_parity,
)
from app.modules.resume.schemas import ResumeContent
from httpx import AsyncClient


async def _register_and_auth(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Export Tester"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_multi_page_pagination_and_all_four_templates_parity() -> None:
    many_bullets = [
        f"Engineered distributed service milestone #{i} reducing P99 latency across edge nodes."
        for i in range(1, 38)
    ]
    content = ResumeContent.model_validate(
        {
            "contact": {
                "full_name": "Avery Lin",
                "email": "avery@example.com",
                "phone": "+1-555-0199",
                "location": "Austin, TX",
                "github_url": "https://github.com/averylin",
            },
            "headline": "Staff Backend Engineer & Distributed Systems Architect",
            "summary": "Delivered **resilient** backend APIs with sub-20ms P99 & high reliability.",
            "technical_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Kubernetes"],
            "soft_skills": ["Technical Mentorship", "Architecture Reviews"],
            "experiences": [
                {
                    "role": "Staff Engineer",
                    "company": "Nexus Cloud",
                    "location": "Austin",
                    "date_range": "2022 - Present",
                    "bullets": many_bullets,
                }
            ],
            "projects": [
                {
                    "name": "StreamGrid",
                    "url": "https://github.com/averylin/streamgrid",
                    "tech_stack": ["Python", "AsyncIO"],
                    "bullets": ["Processed telemetry pipelines cleanly."],
                }
            ],
            "educations": [
                {
                    "institution": "University of Texas",
                    "degree": "B.S.",
                    "field_of_study": "Computer Science",
                    "year": "2019",
                    "gpa": "3.9",
                }
            ],
            "certifications": [{"name": "AWS Solutions Architect", "issuer": "AWS"}],
            "achievements": [
                {"title": "Hackathon Winner", "context": "1st place", "date_label": "2023"}
            ],
            "languages": [{"name": "English", "proficiency": "Native"}],
        }
    )

    for tmpl in ("professional", "modern_minimal", "student_fresher", "technical_dev"):
        docx_bytes = render_resume_docx(
            title="Staff Resume",
            template_id=tmpl,
            section_order=["summary", "skills", "experience", "projects", "education"],
            content=content,
        )
        pdf_bytes = render_resume_pdf(
            title="Staff Resume",
            template_id=tmpl,
            section_order=["summary", "skills", "experience", "projects", "education"],
            content=content,
        )
        assert pdf_bytes.startswith(b"%PDF-")
        assert docx_bytes.startswith(b"PK")

        parity = verify_export_parity(docx_bytes=docx_bytes, pdf_bytes=pdf_bytes)
        assert parity.passed is True
        assert parity.selectable_text_verified is True
        assert parity.token_parity_ratio >= 0.95
        assert parity.pdf_pages >= 2


async def test_export_endpoints_parity_and_idor(client: AsyncClient) -> None:
    headers_a = await _register_and_auth(client, f"exp-a-{uuid.uuid4().hex[:6]}@example.com")
    headers_b = await _register_and_auth(client, f"exp-b-{uuid.uuid4().hex[:6]}@example.com")

    created = await client.post(
        "/api/v1/resumes",
        headers=headers_a,
        json={"title": "Backend CV", "template_id": "technical_dev", "source_mode": "blank"},
    )
    assert created.status_code == 201
    resume_id = created.json()["id"]

    content_payload: dict[str, Any] = created.json()["content_json"]
    content_payload["contact"]["full_name"] = "Jordan Patel"
    content_payload["summary"] = "Python and **FastAPI** builder focused on reliability."
    content_payload["technical_skills"] = ["Python", "FastAPI", "PostgreSQL"]
    patch_res = await client.patch(
        f"/api/v1/resumes/{resume_id}",
        headers=headers_a,
        json={"content_json": content_payload},
    )
    assert patch_res.status_code == 200

    # Export PDF
    pdf_resp = await client.post(
        f"/api/v1/resumes/{resume_id}/export?format=pdf", headers=headers_a
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"].startswith("application/pdf")
    assert pdf_resp.headers["x-export-parity-passed"] == "true"
    assert pdf_resp.content.startswith(b"%PDF-")

    doc = pymupdf.open(stream=pdf_resp.content, filetype="pdf")  # type: ignore[no-untyped-call]
    extracted_pdf = "\n".join(page.get_text("text") for page in doc)
    doc.close()
    assert "Jordan Patel" in extracted_pdf
    assert "FastAPI" in extracted_pdf

    # Export DOCX
    docx_resp = await client.post(
        f"/api/v1/resumes/{resume_id}/export?format=docx", headers=headers_a
    )
    assert docx_resp.status_code == 200
    assert "wordprocessingml" in docx_resp.headers["content-type"]
    word_doc = docx.Document(io.BytesIO(docx_resp.content))
    word_text = "\n".join(p.text for p in word_doc.paragraphs)
    assert "Jordan Patel" in word_text
    assert "FastAPI" in word_text

    # Export parity checks endpoint
    chk = await client.get(f"/api/v1/resumes/{resume_id}/export-checks", headers=headers_a)
    assert chk.status_code == 200
    assert chk.json()["passed"] is True
    assert chk.json()["selectable_text_verified"] is True

    # IDOR blocked with 404
    idor_pdf = await client.post(
        f"/api/v1/resumes/{resume_id}/export?format=pdf", headers=headers_b
    )
    assert idor_pdf.status_code == 404
    idor_chk = await client.get(f"/api/v1/resumes/{resume_id}/export-checks", headers=headers_b)
    assert idor_chk.status_code == 404
