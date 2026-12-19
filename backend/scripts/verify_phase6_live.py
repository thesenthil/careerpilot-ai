"""Controlled Phase 6 Live Verification: Catalog + En/Hi/Ta Adaptive AI + Consent & Postgres.

Usage (from backend/):
    .venv/Scripts/python.exe scripts/verify_phase6_live.py

Safety guarantees:
- Keeps caches inside D:\\.careerpilot_tmp to avoid filling C:.
- Never prints or logs GEMINI_API_KEY or database passwords.
- Uses an isolated in-memory transaction (or rolled-back PostgreSQL tx when reachable)
  with 100% synthetic candidate data.
- Limits external free-tier Gemini calls (at most 3 calls: adaptive turn + eval + Tamil turn).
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

_TMP_DIR = Path(r"D:\.careerpilot_tmp\phase6_verify")
_TMP_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("TMP", str(_TMP_DIR))
os.environ.setdefault("TEMP", str(_TMP_DIR))

import app.modules.applications.models  # noqa: E402, F401
import app.modules.ats.models  # noqa: E402, F401
import app.modules.auth.models  # noqa: E402, F401
import app.modules.coding.models  # noqa: E402, F401
import app.modules.github.models  # noqa: E402, F401
import app.modules.interviews.models  # noqa: E402, F401
import app.modules.jobs.models  # noqa: E402, F401
import app.modules.profile.models  # noqa: E402, F401
import app.modules.resume.models  # noqa: E402, F401
import app.modules.roadmap.models  # noqa: E402, F401
import app.modules.skills.models  # noqa: E402, F401
from app.adapters.speech.gateway import build_speech_status  # noqa: E402
from app.ai.gateway import AIGateway  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.db import Base, create_engine_and_sessionmaker  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.modules.auth.models import ConsentRecord, User  # noqa: E402
from app.modules.interviews.analytics_integrations import (  # noqa: E402
    build_interview_analytics,
    build_post_interview_coaching,
)
from app.modules.interviews.catalog.seeder import ensure_interview_catalog_seeded  # noqa: E402
from app.modules.interviews.company_packs import (  # noqa: E402
    ensure_company_packs_seeded,
    evaluate_star_response,
)
from app.modules.interviews.engine import InterviewEngine  # noqa: E402
from app.modules.interviews.models import InterviewQuestion  # noqa: E402
from app.modules.interviews.schemas import (  # noqa: E402
    SessionCreateRequest,
    SessionTurnSubmitRequest,
)
from sqlalchemy import func, select, text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402


async def _run_exercise(session: AsyncSession, settings: Any, report: dict[str, Any]) -> None:
    await ensure_interview_catalog_seeded(session)
    await ensure_company_packs_seeded(session)
    q_count = int((await session.scalar(select(func.count()).select_from(InterviewQuestion))) or 0)
    report["catalog_question_count"] = q_count

    uid = uuid.uuid4()
    user = User(
        id=uid,
        email=f"live-verify-6g-{uid.hex[:8]}@synthetic.invalid",
        password_hash=hash_password("SyntheticOnly!123"),
        full_name="Synthetic Verify Candidate",
        persona="student",
    )
    session.add(user)
    session.add(ConsentRecord(user_id=uid, consent_type="ai_processing", granted=True))
    await session.flush()

    ai = AIGateway(settings)
    engine = InterviewEngine(session, settings, ai)

    # 1. Start adaptive English session & submit 1 turn (uses Gemini eval + adaptive next turn)
    sess_en = await engine.create_session(
        user_id=uid,
        payload=SessionCreateRequest(
            interview_type="backend",
            mode="text",
            question_count=2,
            target_role="Backend Python Engineer",
            language="en",
            auto_start=True,
        ),
    )
    step_en = await engine.submit_turn(
        user_id=uid,
        session_id=sess_en.id,
        payload=SessionTurnSubmitRequest(
            answer_text=(
                "Idempotency keys let clients safely retry POST payment or booking requests by "
                "caching the first committed outcome keyed by UUID so duplicate retries avoid "
                "double-charging while preserving strong atomicity."
            ),
            answer_source="text",
            duration_seconds=24.0,
        ),
    )
    report["english_live_turn"] = {
        "evaluation_mode": (
            step_en.submitted_turn.evaluation.evaluation_mode
            if step_en.submitted_turn.evaluation
            else "none"
        ),
        "overall_score_est": (
            step_en.submitted_turn.evaluation.overall_score_est
            if step_en.submitted_turn.evaluation
            else None
        ),
        "next_question_generated": bool(
            step_en.next_turn and step_en.next_turn.question_text.strip()
        ),
        "next_adaptive_action": step_en.next_turn.adaptive_action if step_en.next_turn else None,
    }

    # Complete session deterministically without spending extra AI tokens via end_early
    step_end = await engine.submit_turn(
        user_id=uid,
        session_id=sess_en.id,
        payload=SessionTurnSubmitRequest(action="end_early", answer_text="", answer_source="text"),
    )
    assert step_end.completed is True

    # 2. Tamil (ta) adaptive start verify (1 AI turn check)
    sess_ta = await engine.create_session(
        user_id=uid,
        payload=SessionCreateRequest(
            interview_type="technical",
            mode="text",
            question_count=2,
            target_role="Full-Stack Developer",
            language="ta",
            auto_start=True,
        ),
    )
    report["tamil_session_started"] = {
        "language": sess_ta.language,
        "first_prompt_len": len(sess_ta.turns[0].question_text) if sess_ta.turns else 0,
    }

    # 3. Coaching + Analytics + STAR Coach verification
    coaching = await build_post_interview_coaching(
        db=session, settings=settings, user_id=uid, session_id=sess_en.id
    )
    analytics = await build_interview_analytics(db=session, user_id=uid)
    star = evaluate_star_response(
        prompt="Tell me about fixing a production bug.",
        situation="Order export API timed out for large CSV batches during peak college tests.",
        task="Reduce p95 export latency under 1.5s without altering response contracts.",
        action="I profiled N+1 queries and added batched SQL streaming with index tuning.",
        result="P95 latency fell from 6.2s to 0.9s with zero timeout errors over 30 days.",
    )
    report["coaching_recommendations_count"] = {
        "coding": len(coaching.coding_recommendations),
        "sql": len(coaching.sql_recommendations),
        "resources": len(coaching.resource_recommendations),
        "roadmap_tasks": len(coaching.roadmap_task_suggestions),
    }
    report["analytics_summary"] = {
        "completed_sessions": analytics.completed_sessions,
        "technical_readiness_est": analytics.technical_readiness_est,
        "self_reported_confidence_avg": analytics.self_reported_confidence_avg,
    }
    report["star_coach_score"] = star.overall_star_score_est


async def main() -> int:
    settings = get_settings()
    voice_st = build_speech_status(settings)
    report: dict[str, Any] = {
        "gemini_api_key_configured": bool(settings.gemini_api_key.strip()),
        "gemini_model_fast": settings.gemini_model_fast,
        "gemini_model_reasoning": settings.gemini_model_reasoning,
        "paid_services_active": bool(settings.openai_api_key.strip()),
        "code_execution_enabled": settings.code_execution_enabled,
        "voice_capabilities": {
            "stt_provider": voice_st.stt_provider,
            "tts_provider": voice_st.tts_provider,
            "gemini_live_enabled": voice_st.gemini_live_enabled,
            "local_stt_installed": voice_st.local_stt_installed,
            "supported_languages": list(voice_st.supported_languages),
        },
        "database_backend_tested": "untested",
    }

    # Try configured PostgreSQL inside a strictly rolled-back transaction first
    pg_ok = False
    try:
        pg_engine, _ = create_engine_and_sessionmaker(settings.database_url)
        async with pg_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            pg_ok = True
        await pg_engine.dispose()
    except Exception as exc:
        report["postgres_probe_note"] = f"PostgreSQL unreachable ({type(exc).__name__})"

    if pg_ok:
        pg_engine, _ = create_engine_and_sessionmaker(settings.database_url)
        async with pg_engine.connect() as conn:
            tx = await conn.begin()
            async with AsyncSession(bind=conn, expire_on_commit=False) as sess:
                await _run_exercise(sess, settings, report)
            await tx.rollback()
        await pg_engine.dispose()
        report["database_backend_tested"] = "postgresql_rolled_back"
    else:
        mem_engine, mem_factory = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
        async with mem_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with mem_factory() as sess:
            await _run_exercise(sess, settings, report)
        await mem_engine.dispose()
        report["database_backend_tested"] = "sqlite_memory_fallback_live_gemini"

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
