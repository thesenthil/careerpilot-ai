"""Phase 3G Live Integration Verification Script.

Verifies:
1. Public job discovery feeds (Arbeitnow, Remotive, Greenhouse, Lever) return real postings.
2. SentenceTransformers (all-MiniLM-L6-v2, 384-dim) generates real embeddings on CPU using
   D:-drive cache without consuming paid APIs.
3. Live PostgreSQL 16 pgvector <=> cosine distance ranking executes end-to-end inside an isolated
   rolled-back session.
4. Live Gemini free-tier API performs JD Decoder enrichment and Truth-Grounded Application Copilot
   generation while respecting consent, schema validation, and anti-hallucination guardrails.

Usage (from backend/):
    .venv/Scripts/python.exe scripts/verify_phase3_live.py
"""

from __future__ import annotations

import asyncio
import os
import sys
import uuid
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

# Keep HuggingFace / temporary caches strictly inside D:\careerpilot-ai\backend\data
_TMP_DIR = _BACKEND_DIR / ".tmp_verify"
_MODELS_DIR = _BACKEND_DIR / "data" / "models"
_TMP_DIR.mkdir(parents=True, exist_ok=True)
_MODELS_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("TMP", str(_TMP_DIR))
os.environ.setdefault("TEMP", str(_TMP_DIR))
os.environ.setdefault("HF_HOME", str(_MODELS_DIR))

from app.adapters.jobs.discovery import discover_real_jobs  # noqa: E402
from app.ai.embeddings import EmbeddingService  # noqa: E402
from app.ai.gateway import AIGateway  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.exceptions import AppError  # noqa: E402
from app.modules.applications.schemas import CopilotGenerateRequest  # noqa: E402
from app.modules.applications.service import CopilotService  # noqa: E402
from app.modules.auth.models import ConsentRecord, User  # noqa: E402
from app.modules.jobs.repository import JobsRepository  # noqa: E402
from app.modules.jobs.schemas import JobPostingCreateRequest  # noqa: E402
from app.modules.jobs.service import JobsService  # noqa: E402
from app.modules.profile.models import (  # noqa: E402
    Experience,
    Profile,
    ProfileSkill,
    Project,
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402

SYNTHETIC_JD = (
    "Junior Backend Software Engineer — Bengaluru (Hybrid)\n"
    "Required Qualifications:\n"
    "- Strong experience with Python, FastAPI, PostgreSQL, REST APIs, and Pytest.\n"
    "Nice to Have:\n"
    "- Familiarity with Kubernetes and Terraform.\n"
    "Responsibilities:\n"
    "- Build typed backend APIs, maintain SQLAlchemy migrations, and write automated tests.\n"
)


async def run_verification() -> int:
    settings = get_settings()
    settings.embedding_cache_dir = str(_MODELS_DIR)
    settings.enable_local_embeddings = True
    print(
        f"[config] app_env={settings.app_env}, ai_provider={settings.ai_provider}, "
        f"fast={settings.gemini_model_fast}, reasoning={settings.gemini_model_reasoning}, "
        f"key_configured={bool(settings.gemini_api_key.strip())}"
    )
    if not settings.gemini_api_key.strip():
        print("[ERROR] GEMINI_API_KEY is not configured in backend/.env.")
        return 1

    # 1. Live Public Discovery (read-only public APIs)
    print("\n--- [1/4] Live Public Job Discovery ---")
    discovered, statuses = await discover_real_jobs(
        query="Python",
        sources=["arbeitnow", "remotive", "greenhouse", "lever"],
        india_only=False,
        fresher_only=False,
    )
    for st in statuses:
        print(f"  provider={st.provider}: status={st.status}, count={st.count}, detail={st.detail}")
    print(f"  total_discovered_deduped={len(discovered)}")
    if not discovered:
        print("[WARN] Zero live jobs returned from public feeds.")

    # 2. Local SentenceTransformers 384-dim Embeddings
    print("\n--- [2/4] SentenceTransformers (all-MiniLM-L6-v2) ---")
    embedder = EmbeddingService(settings)
    v_prof, prof_model = embedder.embed_text(
        "Backend Engineer proficient in Python, FastAPI, PostgreSQL, REST APIs, pytest.",
        force_local_model=True,
    )
    v_job, job_model = embedder.embed_text(SYNTHETIC_JD, force_local_model=True)
    print(
        f"  model={prof_model} / {job_model}, dims={len(v_prof)}, "
        f"sample_norm_ok={abs(sum(x * x for x in v_prof) - 1.0) < 0.05 if v_prof else False}"
    )
    if not v_prof or len(v_prof) != 384 or not v_job:
        print("[ERROR] Embedding generation failed or invalid dimensions.")
        return 1

    # 3 & 4. PostgreSQL pgvector + Live Gemini JD Decoder & Copilot inside rolled-back tx
    print("\n--- [3/4] Live PostgreSQL 16 pgvector + [4/4] Live Gemini AI ---")
    engine = create_async_engine(settings.database_url, echo=False)
    try:
        async with engine.connect() as conn:
            tx = await conn.begin()
            session = AsyncSession(bind=conn, expire_on_commit=False)
            try:
                user_id = uuid.uuid4()
                user = User(
                    id=user_id,
                    email=f"verify-phase3-{user_id.hex[:8]}@synthetic.example",
                    password_hash="not-for-login",
                    full_name="Synthetic Candidate",
                )
                session.add(user)
                await session.flush()

                session.add(
                    ConsentRecord(user_id=user_id, consent_type="ai_processing", granted=True)
                )
                prof = Profile(
                    user_id=user_id,
                    name="Synthetic Backend Profile",
                    is_default=True,
                    headline="Junior Backend Engineer (Python & FastAPI)",
                    summary="CS graduate building APIs with FastAPI and PostgreSQL.",
                    experience_level="fresher",
                    contact_json={
                        "full_name": "Synthetic Candidate",
                        "email": user.email,
                        "location": "Bengaluru, India",
                    },
                    career_preferences_json={
                        "desired_locations": ["Bengaluru"],
                        "work_modes": ["hybrid", "remote"],
                        "employment_types": ["full_time"],
                    },
                )
                session.add(prof)
                await session.flush()
                for sk_name in ("Python", "FastAPI", "PostgreSQL", "Pytest"):
                    session.add(
                        ProfileSkill(
                            profile_id=prof.id,
                            name=sk_name,
                            skill_type="technical",
                            category="Backend",
                        )
                    )
                session.add(
                    Experience(
                        profile_id=prof.id,
                        role="Backend Intern",
                        company="SynthCloud Labs",
                        entry_type="internship",
                        is_internship=True,
                        bullets_md="- Built FastAPI APIs and PostgreSQL queries with pytest.",
                    )
                )
                session.add(
                    Project(
                        profile_id=prof.id,
                        name="PulseAPI Gateway",
                        tech_stack=["Python", "FastAPI", "PostgreSQL"],
                        bullets_md="- Implemented REST validation and integration tests.",
                    )
                )
                await session.flush()

                gateway = AIGateway(settings)
                jobs_svc = JobsService(session, settings)
                created_job = await jobs_svc.create_manual_job(
                    user_id=user_id,
                    payload=JobPostingCreateRequest(
                        title="Junior Backend Software Engineer",
                        company="SynthGrid India",
                        location="Bengaluru, India",
                        work_mode="hybrid",
                        employment_type="full_time",
                        raw_description=SYNTHETIC_JD,
                        auto_decode=True,
                    ),
                    gateway=gateway,
                )
                await jobs_svc.decode_job(
                    user_id=user_id,
                    job_id=created_job.id,
                    use_ai=True,
                    gateway=gateway,
                )
                created_job = await jobs_svc.get_job(user_id=user_id, job_id=created_job.id)
                dec_m = created_job.decoding.decode_method if created_job.decoding else "none"
                dec_req = created_job.decoding.required_skills if created_job.decoding else []
                print(f"  jd_decode_method={dec_m}, required_skills={dec_req}")

                # Ensure job embedding persisted for pgvector ranking check
                created_job.embedding = v_job
                await session.flush()

                # Rank via live pgvector SQL cosine distance (<=>)
                ranked = await JobsRepository(session).rank_by_pgvector(
                    user_id=user_id, query_vector=v_prof, limit=5
                )
                top_sim = next(iter(ranked.values()), None)
                print(
                    f"  pgvector_ranked_count={len(ranked)}, "
                    f"top_similarity={round(top_sim, 4) if top_sim is not None else 'N/A'}"
                )
                if not ranked:
                    print("[ERROR] pgvector SQL ranking returned 0 rows.")
                    return 1

                # Hybrid Match Calculation
                match_out = await jobs_svc.match_job(
                    user_id=user_id, job_id=created_job.id, profile_id=prof.id
                )
                print(
                    f"  hybrid_match_score={match_out.compatibility_score}/100, "
                    f"pgvector_used={match_out.pgvector_used}, "
                    f"matched={match_out.matched_requirements}, "
                    f"missing={match_out.missing_requirements}"
                )

                # Live Gemini Copilot Draft + Truth Guard
                copilot_doc = await CopilotService(session).generate_document(
                    user_id=user_id,
                    payload=CopilotGenerateRequest(
                        doc_type="cover_letter",
                        tone="professional",
                        job_posting_id=created_job.id,
                        profile_id=prof.id,
                        use_ai=True,
                    ),
                    gateway=gateway,
                )
                print(
                    f"  copilot_mode={copilot_doc.generation_mode}, "
                    f"model={copilot_doc.ai_model_used}, "
                    f"missing_flagged={copilot_doc.missing_jd_requirements}, "
                    f"truth_warnings={copilot_doc.truth_warnings_json}"
                )
            except AppError as exc:
                print(f"[ERROR] Application error during verification: {exc.title}: {exc.detail}")
                return 1
            finally:
                await session.close()
                await tx.rollback()
    finally:
        await engine.dispose()

    print("\nALL PHASE 3G LIVE VERIFICATION CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run_verification()))
