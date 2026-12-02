"""Controlled Phase 5 Live Verification: Postgres + SQL Sandbox + Free-Tier Gemini.

Usage (from backend/):
    .venv/Scripts/python.exe scripts/verify_phase5_live.py

Safety rules:
- Keeps temporary caches strictly under D:\\careerpilot-ai\\backend\\data\\tmp_verify.
- Runs inside a rolled-back PostgreSQL transaction so live DB state stays untouched.
- Never prints or exposes GEMINI_API_KEY or JUDGE0_API_KEY.
- Keeps external free-tier Gemini calls minimal (3 calls total).
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

_TMP_DIR = _BACKEND_DIR / "data" / "tmp_verify"
_TMP_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("TMP", str(_TMP_DIR))
os.environ.setdefault("TEMP", str(_TMP_DIR))

from app.adapters.execution import Judge0ExecutionGateway  # noqa: E402
from app.ai.gateway import AIGateway, redact_secrets  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.exceptions import AppError  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.modules.auth.models import ConsentRecord, User  # noqa: E402
from app.modules.coding.ai_mentor import CodingMentorService  # noqa: E402
from app.modules.coding.assessments_analytics import AssessmentAnalyticsService  # noqa: E402
from app.modules.coding.catalog.seeder import ensure_coding_catalog_seeded  # noqa: E402
from app.modules.coding.placement import PlacementService  # noqa: E402
from app.modules.coding.schemas import (  # noqa: E402
    GenerateProblemPayload,
    RequestHintPayload,
    RequestReviewPayload,
)
from app.modules.coding.service import CodingService  # noqa: E402
from app.modules.coding.sql_engine import SQLPracticeService  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402


async def run_phase5_live_verification() -> int:
    settings = get_settings()
    report: dict[str, Any] = {
        "ai_provider": settings.ai_provider,
        "gemini_model_fast": settings.gemini_model_fast,
        "gemini_model_reasoning": settings.gemini_model_reasoning,
        "gemini_api_key_configured": bool(settings.gemini_api_key.strip()),
        "code_execution_enabled": settings.code_execution_enabled,
        "paid_services_active": bool(settings.openai_api_key.strip()),
    }

    worker_health = await Judge0ExecutionGateway(settings).get_health()
    report["worker_health"] = {
        "worker_reachable": worker_health.worker_reachable,
        "sandbox_isolation_mode": worker_health.sandbox_isolation_mode,
        "blocker_reason": worker_health.blocker_reason,
    }

    engine = create_async_engine(settings.database_url, echo=False)
    conn = await engine.connect()
    trans = await conn.begin()
    session = AsyncSession(bind=conn, expire_on_commit=False)

    try:
        user = User(
            email=f"phase5.verify.{uuid.uuid4().hex[:8]}@synthetic.example",
            password_hash=hash_password("SyntheticPass#2026!"),
            full_name="Jordan Phase5",
            is_active=True,
        )
        session.add(user)
        await session.flush()
        session.add(ConsentRecord(user_id=user.id, consent_type="ai_processing", granted=True))
        await session.flush()

        # 1. Seeded catalog, SQL sandbox, Placement Tracks & Assessments on live PostgreSQL
        await ensure_coding_catalog_seeded(session)
        coding_svc = CodingService(session, settings)
        topics = await coding_svc.list_topics(user_id=user.id)
        probs = await coding_svc.list_problems(user_id=user.id, limit=100)
        report["catalog_pg"] = {"topics": len(topics), "problems": probs.total}

        sql_svc = SQLPracticeService(session, settings)
        challenges = await sql_svc.list_challenges()
        sql_ok = await sql_svc.execute_challenge(
            user_id=user.id,
            challenge_id=challenges[0].id,
            query_sql=(
                "SELECT name, salary FROM employees "
                "WHERE department_id = 1 AND salary >= 150000 ORDER BY salary DESC;"
            ),
        )
        sql_blk = await sql_svc.execute_challenge(
            user_id=user.id,
            challenge_id=challenges[0].id,
            query_sql="DROP TABLE employees;",
        )
        report["sql_sandbox"] = {
            "challenges_count": len(challenges),
            "valid_query_passed": sql_ok.passed,
            "drop_status": sql_blk.status,
        }

        tracks = await PlacementService(session).list_tracks()
        assessments = await AssessmentAnalyticsService(session, settings).list_assessments(
            user_id=user.id
        )
        report["placement_and_assessments"] = {
            "placement_tracks": len(tracks),
            "preseeded_assessments": len(assessments),
        }

        # 2. Live free-tier Gemini verification (3 concise calls)
        if not settings.gemini_api_key.strip():
            report["gemini_live"] = {"skipped": "GEMINI_API_KEY missing"}
            print(redact_secrets(json.dumps(report, indent=2)))
            return 1

        ai_gw = AIGateway(settings)
        mentor = CodingMentorService(session, settings)
        sample_pid = probs.items[0].id

        try:
            hint = await mentor.request_hint(
                user_id=user.id,
                problem_id=sample_pid,
                payload=RequestHintPayload(
                    language="python",
                    hint_level=2,
                    source_code="def solve():\n    # stuck here\n    pass\n",
                    use_ai=True,
                ),
                ai_gateway=ai_gw,
            )
            report["gemini_hint"] = {
                "mode": hint.generation_mode,
                "hint_level": hint.hint_level,
                "chars": len(hint.hint_text),
            }
        except AppError as exc:
            report["gemini_hint"] = {"error": redact_secrets(exc.detail)}

        try:
            rev = await mentor.request_review(
                user_id=user.id,
                problem_id=sample_pid,
                payload=RequestReviewPayload(
                    review_kind="debug",
                    language="python",
                    source_code="arr = [1, 2, 3]\nprint(sum(arr))\n",
                    use_ai=True,
                ),
                ai_gateway=ai_gw,
            )
            report["gemini_debug_review"] = {
                "mode": rev.generation_mode,
                "est_time": rev.estimated_time_complexity,
                "issues_count": len(rev.issues),
            }
        except AppError as exc:
            report["gemini_debug_review"] = {"error": redact_secrets(exc.detail)}

        try:
            gen = await mentor.generate_problem(
                user_id=user.id,
                payload=GenerateProblemPayload(
                    topic_slug="arrays",
                    difficulty="easy",
                    focus_concept="prefix sums",
                ),
                ai_gateway=ai_gw,
            )
            report["gemini_problem_generator"] = {
                "title": gen.title,
                "source_type": gen.source_type,
                "verification_status": gen.verification_status,
                "is_assessment_eligible": gen.is_assessment_eligible,
            }
        except AppError as exc:
            report["gemini_problem_generator"] = {"error": redact_secrets(exc.detail)}

        print(redact_secrets(json.dumps(report, indent=2)))
        return 0
    finally:
        await session.close()
        await trans.rollback()
        await conn.close()
        await engine.dispose()
        shutil.rmtree(_TMP_DIR, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run_phase5_live_verification()))
