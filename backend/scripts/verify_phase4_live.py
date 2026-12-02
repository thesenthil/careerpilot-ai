"""Controlled Phase 4 Live Verification: Public GitHub + Free-Tier Gemini + Postgres pgvector.

Usage (from backend/):
    .venv/Scripts/python.exe scripts/verify_phase4_live.py

Safety rules:
- Keeps all ML/HF caches on D:\\careerpilot-ai\\backend\\data\\models (never C:).
- Never prints or exposes GEMINI_API_KEY or GITHUB_API_TOKEN.
- Runs inside a rolled-back PostgreSQL transaction so live DB state stays untouched.
- Uses ONLY synthetic candidate data and public unauthenticated/configured GitHub data.
- Honors GitHub rate limits honestly without retrying in loops or fabricating results.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Any

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

_MODELS_DIR = _BACKEND_DIR / "data" / "models"
_TMP_DIR = _BACKEND_DIR / "data" / "tmp_verify"
_MODELS_DIR.mkdir(parents=True, exist_ok=True)
_TMP_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(_MODELS_DIR))
os.environ.setdefault("TORCH_HOME", str(_MODELS_DIR))
os.environ.setdefault("TMP", str(_TMP_DIR))
os.environ.setdefault("TEMP", str(_TMP_DIR))

from app.ai.embeddings import EmbeddingService  # noqa: E402
from app.ai.gateway import AIGateway, redact_secrets  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.exceptions import AppError  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.modules.auth.models import ConsentRecord, User  # noqa: E402
from app.modules.github.schemas import (  # noqa: E402
    GitHubAnalyzeRequest,
    PortfolioReportGenerateRequest,
)
from app.modules.github.service import GitHubService  # noqa: E402
from app.modules.profile.models import Profile, ProfileSkill  # noqa: E402
from app.modules.roadmap.schemas import RoadmapCreateRequest  # noqa: E402
from app.modules.roadmap.service import RoadmapService  # noqa: E402
from app.modules.skills.models import SkillTaxonomyNode  # noqa: E402
from app.modules.skills.schemas import SkillGapAnalyzeRequest  # noqa: E402
from app.modules.skills.service import SkillsService  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402


async def run_phase4_live_verification() -> int:
    settings = get_settings()
    report: dict[str, Any] = {
        "ai_provider": settings.ai_provider,
        "gemini_model_fast": settings.gemini_model_fast,
        "gemini_model_reasoning": settings.gemini_model_reasoning,
        "gemini_api_key_configured": bool(settings.gemini_api_key.strip()),
        "github_token_configured": bool(settings.github_api_token.strip()),
        "paid_services_active": bool(settings.openai_api_key.strip()),
    }

    embedder = EmbeddingService(settings)
    vec, emb_backend = embedder.embed_text(
        "Python FastAPI PostgreSQL REST backend services and Docker containers",
        force_local_model=True,
    )
    report["embeddings"] = {
        "model": settings.embedding_model_name,
        "backend": emb_backend,
        "dimension": len(vec),
        "cache_dir": str(_MODELS_DIR),
    }

    engine = create_async_engine(settings.database_url, echo=False)
    conn = await engine.connect()
    trans = await conn.begin()
    session = AsyncSession(bind=conn, expire_on_commit=False)

    try:
        # 1. Verify pgvector extension & cosine distance query on skill_taxonomy_nodes
        test_slug = f"verify-fastapi-{uuid.uuid4().hex[:8]}"
        tax_node = SkillTaxonomyNode(
            slug=test_slug,
            canonical_name="FastAPI Verify Node",
            category="backend_api",
            aliases=["fastapi"],
            prerequisites=["python"],
            related_slugs=["rest-apis"],
            embedding=vec,
        )
        session.add(tax_node)
        await session.flush()

        pgvec_res = (
            await session.execute(
                text(
                    "SELECT slug, 1 - (embedding <=> CAST(:qvec AS vector)) AS cosine_sim "
                    "FROM skill_taxonomy_nodes WHERE slug = :slug"
                ),
                {"qvec": "[" + ",".join(str(x) for x in vec) + "]", "slug": test_slug},
            )
        ).first()
        report["pgvector_check"] = {
            "query_succeeded": pgvec_res is not None,
            "cosine_similarity": round(float(pgvec_res[1]), 4) if pgvec_res else None,
        }

        # 2. Seed ephemeral synthetic candidate inside rolled-back tx
        user = User(
            email=f"phase4.verify.{uuid.uuid4().hex[:8]}@synthetic.example",
            password_hash=hash_password("SyntheticPass#2026!"),
            full_name="Jordan Synthetic",
            is_active=True,
        )
        session.add(user)
        await session.flush()

        session.add(ConsentRecord(user_id=user.id, consent_type="ai_processing", granted=True))
        profile = Profile(
            user_id=user.id,
            name="Backend Student Profile",
            headline="CS Undergrad · Python & SQL Builder",
            summary="Synthetic candidate building FastAPI APIs and SQL schemas.",
            experience_level="student",
            target_roles=["Backend Software Engineer"],
            is_default=True,
        )
        session.add(profile)
        await session.flush()
        session.add_all(
            [
                ProfileSkill(
                    profile_id=profile.id,
                    name="Python",
                    skill_type="technical",
                    category="Technical",
                    proficiency=4,
                ),
                ProfileSkill(
                    profile_id=profile.id,
                    name="SQL",
                    skill_type="technical",
                    category="Technical",
                    proficiency=4,
                ),
            ]
        )
        await session.flush()

        # 3. Live public GitHub inspection check (handles rate limits honestly)
        gh_service = GitHubService(session, settings)
        conn_id: uuid.UUID | None = None
        try:
            gh_detail = await gh_service.analyze_target(
                user_id=user.id,
                payload=GitHubAnalyzeRequest(
                    github_target="https://github.com/octocat/Hello-World",
                    profile_id=profile.id,
                    max_repos=1,
                ),
            )
            conn_id = gh_detail.id
            report["github_live"] = {
                "status": "OK",
                "target": "octocat/Hello-World",
                "repos_inspected": len(gh_detail.repositories),
                "first_repo": gh_detail.repositories[0].repo_full_name
                if gh_detail.repositories
                else None,
            }
        except AppError as exc:
            report["github_live"] = {
                "status": "RATE_LIMITED_OR_UNAVAILABLE"
                if exc.status_code in {429, 503}
                else f"ERROR_{exc.status_code}",
                "detail": redact_secrets(exc.detail),
            }

        # 4. Controlled free-tier Gemini calls (at most 3 tight fast-tier calls)
        if not settings.gemini_api_key.strip():
            report["gemini_live"] = {"status": "PENDING_API_KEY"}
            print(json.dumps(report, indent=2))
            return 1

        gateway = AIGateway(settings)

        # Call 1: Portfolio Report (if GitHub live succeeded)
        if conn_id is not None:
            try:
                p_rep = await gh_service.generate_portfolio_report(
                    user_id=user.id,
                    connection_id=conn_id,
                    payload=PortfolioReportGenerateRequest(
                        target_role="Backend Software Engineer",
                        profile_id=profile.id,
                        use_ai=True,
                    ),
                    gateway=gateway,
                )
                report["gemini_portfolio_review"] = {
                    "generation_mode": p_rep.generation_mode,
                    "readiness_score": p_rep.readiness_score,
                    "suggestions_count": len(p_rep.resume_project_suggestions_json),
                    "disclaimer_present": bool(p_rep.score_disclaimer.strip()),
                }
            except AppError as exc:
                report["gemini_portfolio_review"] = {"error": redact_secrets(exc.detail)}

        # Call 2: Skill Gap Analysis with AI priority & actionable insights
        skills_service = SkillsService(session, settings)
        gap_rep = await skills_service.analyze_gaps(
            user_id=user.id,
            payload=SkillGapAnalyzeRequest(
                target_role="Backend Software Engineer",
                learning_mode="campus_placement",
                profile_id=profile.id,
                custom_target_skills=["Python", "FastAPI", "Docker", "PostgreSQL"],
                use_ai=True,
            ),
            gateway=gateway,
        )
        report["gemini_skill_gap"] = {
            "generation_mode": gap_rep.generation_mode,
            "readiness_score": gap_rep.readiness_score,
            "items_count": len(gap_rep.items),
            "next_actions_count": len(gap_rep.next_actions_json),
        }

        # Call 3: Personalized Roadmap Refinement
        rm_service = RoadmapService(session, settings)
        rm = await rm_service.create_roadmap(
            user_id=user.id,
            payload=RoadmapCreateRequest(
                target_role="Backend Software Engineer",
                learning_mode="campus_placement",
                profile_id=profile.id,
                skill_gap_report_id=gap_rep.id,
                duration_days=14,
                daily_minutes=60,
                weekly_days=5,
                use_ai=True,
            ),
            gateway=gateway,
        )
        report["gemini_roadmap_refine"] = {
            "generation_mode": rm.generation_mode,
            "milestones_count": len(rm.milestones),
            "tasks_count": len(rm.tasks),
        }

        print(redact_secrets(json.dumps(report, indent=2)))
        return 0
    finally:
        await session.close()
        await trans.rollback()
        await conn.close()
        await engine.dispose()
        if _TMP_DIR.exists():
            import shutil

            shutil.rmtree(_TMP_DIR, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run_phase4_live_verification()))
