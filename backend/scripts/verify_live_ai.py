"""Live Gemini Free-Tier & Synthetic End-to-End Verification Script.

Usage (from repo root or backend/):
    .venv/Scripts/python.exe scripts/verify_live_ai.py

Safety rules:
- Never prints or logs API keys.
- Uses ONLY synthetic candidate data and synthetic job descriptions.
- Uses an isolated in-memory SQLite database (never touches live dev/prod Postgres).
- Reports PENDING_API_KEY honestly if GEMINI_API_KEY is missing/unset.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

# Allow running cleanly as `python scripts/verify_live_ai.py` from backend/
_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.ai.gateway import AIGateway, GeminiProvider  # noqa: E402
from app.ai.rate_limiter import AIRateLimiter  # noqa: E402
from app.ai.schemas import ResumeSummarySuggestionAI  # noqa: E402
from app.core.config import Settings, get_settings  # noqa: E402
from app.core.db import Base, create_engine_and_sessionmaker  # noqa: E402
from app.core.exceptions import ForbiddenError, ServiceUnavailableError  # noqa: E402
from app.modules.ats.schemas import ATSAnalyzeRequest  # noqa: E402
from app.modules.ats.service import ATSService  # noqa: E402
from app.modules.auth.models import AuditLog  # noqa: E402
from app.modules.auth.repository import AuthRepository  # noqa: E402
from app.modules.resume.models import Resume, UploadedResume  # noqa: E402
from app.modules.resume.schemas import (  # noqa: E402
    AIBulletImproveRequest,
    AISummaryRequest,
    AITailorResumeRequest,
    ParsedResumeDraft,
    ResumeContent,
)
from app.modules.resume.service import ResumeBuilderService, ResumeUploadService  # noqa: E402
from sqlalchemy import select  # noqa: E402

SYNTHETIC_RESUME_TEXT = (
    "Casey Jordan\ncasey.jordan@synthetic.example\nAustin, TX\n"
    "SUMMARY\nEntry-level Python developer building REST backends.\n"
    "SKILLS\nPython, FastAPI, PostgreSQL, Docker\n"
    "EXPERIENCE\nBackend Intern — SynthCloud Labs (Summer 2025)\n"
    "- Built FastAPI endpoints for internal reporting.\n"
    "- Wrote PostgreSQL migrations and unit tests.\n"
    "EDUCATION\nB.S. Computer Science, Example Tech University, 2025\n"
)

SYNTHETIC_JD = (
    "Backend Software Engineer (Junior)\n"
    "Required Qualifications:\n"
    "- Strong Python and FastAPI API development skills.\n"
    "- Experience working with PostgreSQL databases and Docker.\n"
    "Preferred:\n"
    "- Familiarity with Kubernetes deployment pipelines.\n"
)


async def run_verification(*, require_key: bool) -> int:
    settings = get_settings()
    report: dict[str, object] = {
        "ai_provider": settings.ai_provider,
        "gemini_model_fast": settings.gemini_model_fast,
        "gemini_model_reasoning": settings.gemini_model_reasoning,
        "api_key_configured": bool(settings.gemini_api_key.strip()),
        "paid_services_active": bool(settings.openai_api_key.strip()),
    }

    if not settings.gemini_api_key.strip():
        report["live_api_status"] = "PENDING_API_KEY"
        report["message"] = (
            "GEMINI_API_KEY is not set in environment or backend/.env. "
            "Skipping external network calls without fabricating results."
        )
        print(json.dumps(report, indent=2))
        return 1 if require_key else 0

    if settings.ai_provider != "gemini":
        report["live_api_status"] = "SKIPPED_PROVIDER_NOT_GEMINI"
        print(json.dumps(report, indent=2))
        return 1

    # Isolated in-memory test database (zero impact on Postgres user data)
    engine, session_factory = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    provider = GeminiProvider(settings)
    available_models = provider.list_generate_models()
    report["configured_models_available"] = {
        settings.gemini_model_fast: settings.gemini_model_fast in available_models,
        settings.gemini_model_reasoning: settings.gemini_model_reasoning in available_models,
    }
    report["available_flash_models_sample"] = [m for m in available_models if "flash" in m][:15]

    gateway = AIGateway(
        settings,
        rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=20),
    )

    async with session_factory() as session:
        auth_repo = AuthRepository(session)
        user = await auth_repo.create_user(
            email="synthetic-live-check@example.com",
            password_hash="not-used-in-direct-service-test",
            full_name="Casey Jordan",
            persona="developer",
            preferred_language="en",
        )

        # 1. Verify consent block before granting/testing live AI
        await auth_repo.upsert_consent(user_id=user.id, consent_type="ai_processing", granted=False)
        try:
            await gateway.generate_structured(
                session=session,
                user_id=user.id,
                action="consent_probe",
                system_prompt="Return JSON",
                user_prompt="ping",
                response_schema=ResumeSummarySuggestionAI,
                tier="fast",
            )
            raise AssertionError("Consent guard failed to block external AI call.")
        except ForbiddenError:
            report["consent_guard"] = "passed"

        # Enable synthetic test consent cleanly
        await auth_repo.upsert_consent(user_id=user.id, consent_type="ai_processing", granted=True)

        # 2. Live AI Resume Parsing on synthetic upload
        up = UploadedResume(
            user_id=user.id,
            original_filename="synthetic_casey.pdf",
            file_extension=".pdf",
            file_size_bytes=len(SYNTHETIC_RESUME_TEXT),
            sha256_hash="0" * 64,
            storage_rel_path="synthetic/synthetic_casey.pdf",
            page_count=1,
            extracted_text=SYNTHETIC_RESUME_TEXT,
            parsed_draft_json={},
            warnings_json=[],
            injection_flagged=False,
            parse_method="deterministic",
        )
        session.add(up)
        await session.flush()

        upload_svc = ResumeUploadService(session, settings)
        parsed = await upload_svc.ai_assist_parse(
            user_id=user.id, upload_id=up.id, gateway=gateway
        )
        draft = ParsedResumeDraft.model_validate(parsed.parsed_draft_json)
        parsed_skills = [s.name for s in draft.skills]
        assert "Kubernetes" not in parsed_skills, "Truth-Guard violation in resume parse"
        report["ai_resume_parse"] = {
            "status": "passed",
            "skills_count": len(parsed_skills),
        }

        # Seed synthetic Resume record
        resume_content = ResumeContent.model_validate(
            {
                "contact": {"full_name": "Casey Jordan", "email": "casey.jordan@synthetic.example"},
                "headline": "Backend Developer",
                "summary": "",
                "technical_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
                "experiences": [
                    {
                        "role": "Backend Intern",
                        "company": "SynthCloud Labs",
                        "date_range": "Summer 2025",
                        "bullets": [
                            "Built FastAPI endpoints for internal reporting.",
                            "Wrote PostgreSQL migrations and unit tests.",
                        ],
                    }
                ],
                "educations": [
                    {
                        "institution": "Example Tech University",
                        "degree": "B.S.",
                        "field_of_study": "Computer Science",
                        "year": "2025",
                    }
                ],
            }
        )
        resume = Resume(
            user_id=user.id,
            title="Synthetic Casey Resume",
            template_id="technical_dev",
            section_order_json=["summary", "skills", "experience", "education"],
            content_json=resume_content.model_dump(),
        )
        session.add(resume)
        await session.flush()

        builder = ResumeBuilderService(session)

        # 3. Live AI Summary Generation
        sum_out = await builder.generate_summary(
            user_id=user.id,
            resume_id=resume.id,
            payload=AISummaryRequest(target_role="Backend Software Engineer"),
            gateway=gateway,
        )
        assert "Kubernetes" not in sum_out.data.suggested_summary
        report["ai_summary"] = {
            "status": "passed",
            "model": sum_out.usage.model,
            "total_tokens": sum_out.usage.total_tokens,
        }

        # 4. Live AI Bullet Improvement
        bul_out = await builder.improve_bullets(
            user_id=user.id,
            resume_id=resume.id,
            payload=AIBulletImproveRequest(
                bullets=["Built FastAPI endpoints for internal reporting."],
                target_role="Backend Software Engineer",
            ),
            gateway=gateway,
        )
        first_item = bul_out.data.improvements[0]
        report["ai_bullet_improvement"] = {
            "status": "passed",
            "requires_metric_confirmation": first_item.requires_metric_confirmation,
            "model": bul_out.usage.model,
        }

        # 5. Live AI Job Tailoring
        tail_out = await builder.tailor_for_job(
            user_id=user.id,
            resume_id=resume.id,
            payload=AITailorResumeRequest(
                job_title="Backend Software Engineer",
                job_description=SYNTHETIC_JD,
            ),
            gateway=gateway,
        )
        assert "Kubernetes" not in [s for s in tail_out.data.emphasized_existing_skills]
        report["ai_tailor"] = {
            "status": "passed",
            "missing_gap_warning": tail_out.data.missing_jd_skills_gap_warning,
            "model": tail_out.usage.model,
        }

        # 6. Live AI-Enhanced ATS Analysis
        ats_svc = ATSService(session, settings)
        ats_out = await ats_svc.analyze(
            user_id=user.id,
            payload=ATSAnalyzeRequest(
                resume_id=resume.id,
                job_title="Backend Software Engineer",
                company_name="Synthetic Corp",
                job_description=SYNTHETIC_JD,
                use_ai=True,
            ),
            gateway=gateway,
        )
        assert ats_out.analysis_method == "hybrid_ai"
        report["ai_ats_analysis"] = {
            "status": "passed",
            "overall_score": ats_out.overall_score,
            "ai_status": ats_out.ai_status,
        }

        # 7. Invalid-model error handling probe
        bad_settings = Settings(
            app_env="test",
            gemini_api_key=settings.gemini_api_key,
            gemini_model_fast="gemini-nonexistent-invalid-model",
            gemini_model_reasoning="gemini-nonexistent-invalid-model",
        )
        try:
            await AIGateway(
                bad_settings,
                rate_limiter=AIRateLimiter(redis_url="memory://", max_per_minute=20),
            ).generate_structured(
                session=session,
                user_id=user.id,
                action="invalid_model_probe",
                system_prompt="ping",
                user_prompt="ping",
                response_schema=ResumeSummarySuggestionAI,
                tier="fast",
            )
            raise AssertionError("Expected ServiceUnavailableError on invalid model ID.")
        except ServiceUnavailableError as exc:
            report["invalid_model_guard"] = {"status": "passed", "detail": exc.detail[:120]}

        audits = (await session.scalars(select(AuditLog).where(AuditLog.user_id == user.id))).all()
        report["audit_token_events"] = len(audits)
        await session.commit()

    await engine.dispose()
    report["live_api_status"] = "PASSED"
    print(json.dumps(report, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="CareerPilot AI Live Gemini Verification")
    parser.add_argument(
        "--require-key",
        action="store_true",
        help="Exit non-zero when GEMINI_API_KEY is unset.",
    )
    args = parser.parse_args()
    return asyncio.run(run_verification(require_key=args.require_key))


if __name__ == "__main__":
    raise SystemExit(main())
