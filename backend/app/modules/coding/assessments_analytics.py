"""Phase 5F Timed Mock Assessments, Adaptive Practice Recommender & Coding Analytics."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.modules.coding.catalog.seeder import ensure_coding_catalog_seeded
from app.modules.coding.models import (
    AssessmentAttempt,
    AssessmentDefinition,
    AssessmentSubmission,
    CodingActivityEvent,
    CodingProblem,
)
from app.modules.coding.repository import CodingRepository
from app.modules.coding.schemas import (
    ActivityDayItem,
    AdaptiveRecommendationItem,
    AdaptiveRecommendationsOut,
    AddToRoadmapOut,
    AddToRoadmapRequest,
    AssessmentAttemptOut,
    AssessmentAutosaveRequest,
    AssessmentCreateRequest,
    AssessmentDefinitionOut,
    CodingAnalyticsOut,
    DifficultyBreakdownItem,
    TopicAnalyticsItem,
)
from app.modules.roadmap.repository import RoadmapRepository
from app.modules.roadmap.schemas import LearningTaskCreateRequest
from app.modules.roadmap.service import RoadmapService
from app.modules.skills.repository import SkillsRepository


@dataclass(frozen=True)
class _SystemAssessmentSpec:
    title: str
    mode: str
    duration_minutes: int
    allow_ai_hints: bool
    topics: tuple[str, ...]
    difficulties: tuple[str, ...]
    count: int


_SYSTEM_ASSESSMENTS: tuple[_SystemAssessmentSpec, ...] = (
    _SystemAssessmentSpec(
        title="Quick DSA Screen Simulation (30 min)",
        mode="timed_mock",
        duration_minutes=30,
        allow_ai_hints=False,
        topics=("arrays", "strings", "hash_tables"),
        difficulties=("easy", "medium"),
        count=2,
    ),
    _SystemAssessmentSpec(
        title="Full Engineering Interview Round (60 min)",
        mode="timed_mock",
        duration_minutes=60,
        allow_ai_hints=False,
        topics=("two_pointers", "trees", "dp", "graphs"),
        difficulties=("easy", "medium", "hard"),
        count=3,
    ),
    _SystemAssessmentSpec(
        title="Guided Timed Practice (AI Allowed · 45 min)",
        mode="guided_timed",
        duration_minutes=45,
        allow_ai_hints=True,
        topics=("sliding_window", "binary_search", "stacks"),
        difficulties=("easy", "medium"),
        count=2,
    ),
)

_SKILL_TO_CODING_TOPICS: dict[str, list[str]] = {
    "python": ["arrays", "strings", "hash_tables"],
    "algorithms": ["sorting", "binary_search", "dp", "graphs"],
    "data_structures": ["linked_lists", "stacks", "queues", "trees", "heaps"],
    "sql": ["sql"],
    "databases": ["sql"],
    "backend": ["hash_tables", "queues", "graphs", "concurrency_design"],
    "system_design": ["queues", "heaps", "graphs", "trie_segment_fenwick"],
}


def _as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


async def ensure_assessment_definitions_seeded(session: AsyncSession) -> None:
    """Seed deterministic system assessment templates using verified eligible problems only."""
    await ensure_coding_catalog_seeded(session)
    existing = set(
        (
            await session.scalars(
                select(AssessmentDefinition.title).where(AssessmentDefinition.user_id.is_(None))
            )
        ).all()
    )
    eligible = list(
        (
            await session.scalars(
                select(CodingProblem)
                .where(
                    CodingProblem.owner_user_id.is_(None),
                    CodingProblem.verification_status == "verified",
                    CodingProblem.is_assessment_eligible.is_(True),
                )
                .order_by(CodingProblem.difficulty.asc(), CodingProblem.slug.asc())
            )
        ).all()
    )
    if not eligible:
        return

    added = 0
    for spec in _SYSTEM_ASSESSMENTS:
        if spec.title in existing:
            continue
        topics = set(spec.topics)
        diffs = set(spec.difficulties)
        matched = [
            p for p in eligible if p.primary_topic_slug in topics and p.difficulty in diffs
        ]
        chosen = matched[: spec.count]
        if len(chosen) < spec.count:
            chosen = eligible[: spec.count]
        session.add(
            AssessmentDefinition(
                user_id=None,
                title=spec.title,
                mode=spec.mode,
                duration_minutes=spec.duration_minutes,
                allow_ai_hints=spec.allow_ai_hints,
                problem_ids_json=[str(p.id) for p in chosen],
                difficulty_mix_json={
                    d: sum(1 for p in chosen if p.difficulty == d)
                    for d in ("easy", "medium", "hard")
                },
            )
        )
        added += 1
    if added > 0:
        await session.flush()


class AssessmentAnalyticsService:
    """Manages timed mock coding assessments, adaptive guidance, and readiness analytics."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings
        self._repo = CodingRepository(session)

    async def list_assessments(self, *, user_id: uuid.UUID) -> list[AssessmentDefinitionOut]:
        await ensure_assessment_definitions_seeded(self._session)
        rows = list(
            (
                await self._session.scalars(
                    select(AssessmentDefinition)
                    .where(
                        or_(
                            AssessmentDefinition.user_id.is_(None),
                            AssessmentDefinition.user_id == user_id,
                        )
                    )
                    .order_by(AssessmentDefinition.created_at.desc())
                )
            ).all()
        )
        return [
            AssessmentDefinitionOut(
                id=d.id,
                title=d.title,
                mode=d.mode,
                duration_minutes=d.duration_minutes,
                allow_ai_hints=d.allow_ai_hints,
                problem_count=len(d.problem_ids_json or []),
                disclaimer=d.disclaimer,
                is_custom=d.user_id is not None,
            )
            for d in rows
        ]

    async def create_custom_assessment(
        self, *, user_id: uuid.UUID, payload: AssessmentCreateRequest
    ) -> AssessmentDefinitionOut:
        await ensure_coding_catalog_seeded(self._session)
        stmt = select(CodingProblem).where(
            or_(CodingProblem.owner_user_id.is_(None), CodingProblem.owner_user_id == user_id),
            CodingProblem.verification_status == "verified",
            CodingProblem.is_assessment_eligible.is_(True),
        )
        if payload.topics:
            stmt = stmt.where(
                CodingProblem.primary_topic_slug.in_([t.strip().lower() for t in payload.topics])
            )
        if payload.difficulties:
            stmt = stmt.where(CodingProblem.difficulty.in_(payload.difficulties))
        stmt = stmt.order_by(CodingProblem.difficulty.asc(), CodingProblem.slug.asc()).limit(
            payload.problem_count
        )
        problems = list((await self._session.scalars(stmt)).all())
        if not problems:
            raise AppError(
                status_code=400,
                title="NoEligibleProblems",
                detail=(
                    "No verified assessment-eligible problems matched the selected filters. "
                    "Unverified AI drafts are excluded from scored assessments."
                ),
            )
        defn = AssessmentDefinition(
            user_id=user_id,
            title=payload.title.strip(),
            mode="timed_mock" if not payload.allow_ai_hints else "guided_timed",
            duration_minutes=payload.duration_minutes,
            allow_ai_hints=payload.allow_ai_hints,
            problem_ids_json=[str(p.id) for p in problems],
            difficulty_mix_json={
                d: sum(1 for p in problems if p.difficulty == d)
                for d in ("easy", "medium", "hard")
            },
        )
        self._session.add(defn)
        await self._session.flush()
        return AssessmentDefinitionOut(
            id=defn.id,
            title=defn.title,
            mode=defn.mode,
            duration_minutes=defn.duration_minutes,
            allow_ai_hints=defn.allow_ai_hints,
            problem_count=len(defn.problem_ids_json),
            disclaimer=defn.disclaimer,
            is_custom=True,
        )

    async def _build_attempt_out(
        self, *, attempt: AssessmentAttempt, defn: AssessmentDefinition
    ) -> AssessmentAttemptOut:
        now = datetime.now(UTC)
        exp = _as_utc(attempt.expires_at)
        remaining = (
            max(0, int((exp - now).total_seconds()))
            if attempt.status == "in_progress"
            else 0
        )
        subs = list(
            (
                await self._session.scalars(
                    select(AssessmentSubmission).where(
                        AssessmentSubmission.attempt_id == attempt.id
                    )
                )
            ).all()
        )
        accepted_ids = sorted({str(s.problem_id) for s in subs if s.is_accepted})
        autosave_clean = {
            str(k): str(v) for k, v in (attempt.autosave_state_json or {}).items()
        }
        return AssessmentAttemptOut(
            attempt_id=attempt.id,
            assessment_id=attempt.assessment_id,
            title=defn.title,
            status=attempt.status,
            allow_ai_hints=defn.allow_ai_hints,
            started_at=attempt.started_at,
            expires_at=attempt.expires_at,
            completed_at=attempt.completed_at,
            remaining_seconds=remaining,
            score_pct=attempt.score_pct,
            assigned_problem_ids=[str(pid) for pid in (defn.problem_ids_json or [])],
            accepted_problem_ids=accepted_ids,
            autosave_state_json=autosave_clean,
            disclaimer=defn.disclaimer,
        )

    async def _sync_expiry_if_needed(
        self, *, attempt: AssessmentAttempt, defn: AssessmentDefinition
    ) -> None:
        now = datetime.now(UTC)
        if attempt.status == "in_progress" and _as_utc(attempt.expires_at) < now:
            await self._finalize_attempt_record(attempt=attempt, defn=defn, final_status="expired")

    async def _finalize_attempt_record(
        self, *, attempt: AssessmentAttempt, defn: AssessmentDefinition, final_status: str
    ) -> None:
        now = datetime.now(UTC)
        subs = list(
            (
                await self._session.scalars(
                    select(AssessmentSubmission).where(
                        AssessmentSubmission.attempt_id == attempt.id
                    )
                )
            ).all()
        )
        assigned = {str(p) for p in (defn.problem_ids_json or [])}
        accepted = {
            str(s.problem_id) for s in subs if s.is_accepted and str(s.problem_id) in assigned
        }
        total = max(1, len(assigned))
        score_pct = round((len(accepted) / total) * 100.0, 1)

        attempt.status = final_status
        attempt.completed_at = now
        attempt.score_pct = score_pct
        attempt.results_summary_json = {
            "problem_ids": list(assigned),
            "accepted_problem_ids": list(accepted),
            "total_submissions": len(subs),
            "score_pct": score_pct,
        }
        self._session.add(
            CodingActivityEvent(
                user_id=attempt.user_id,
                event_type="assessment_finalized",
                topic_slug="assessment",
                metadata_json={"score_pct": score_pct, "status": final_status},
            )
        )
        await self._session.flush()

    async def start_assessment(
        self, *, user_id: uuid.UUID, assessment_id: uuid.UUID
    ) -> AssessmentAttemptOut:
        defn = await self._repo.get_assessment_definition(
            user_id=user_id, assessment_id=assessment_id
        )
        if defn is None:
            raise NotFoundError("Assessment definition not found.")

        existing = await self._session.scalar(
            select(AssessmentAttempt)
            .where(
                AssessmentAttempt.user_id == user_id,
                AssessmentAttempt.assessment_id == defn.id,
                AssessmentAttempt.status == "in_progress",
            )
            .order_by(AssessmentAttempt.started_at.desc())
        )
        if existing is not None:
            await self._sync_expiry_if_needed(attempt=existing, defn=defn)
            if existing.status == "in_progress":
                return await self._build_attempt_out(attempt=existing, defn=defn)

        now = datetime.now(UTC)
        attempt = AssessmentAttempt(
            user_id=user_id,
            assessment_id=defn.id,
            status="in_progress",
            started_at=now,
            expires_at=now + timedelta(minutes=defn.duration_minutes),
            results_summary_json={"problem_ids": list(defn.problem_ids_json or [])},
            autosave_state_json={},
        )
        self._session.add(attempt)
        await self._session.flush()
        return await self._build_attempt_out(attempt=attempt, defn=defn)

    async def list_attempts(self, *, user_id: uuid.UUID) -> list[AssessmentAttemptOut]:
        attempts = list(
            (
                await self._session.scalars(
                    select(AssessmentAttempt)
                    .where(AssessmentAttempt.user_id == user_id)
                    .order_by(AssessmentAttempt.started_at.desc())
                    .limit(20)
                )
            ).all()
        )
        out: list[AssessmentAttemptOut] = []
        for att in attempts:
            defn = await self._repo.get_assessment_definition(
                user_id=user_id, assessment_id=att.assessment_id
            )
            if defn is None:
                continue
            await self._sync_expiry_if_needed(attempt=att, defn=defn)
            out.append(await self._build_attempt_out(attempt=att, defn=defn))
        return out

    async def get_attempt(
        self, *, user_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> AssessmentAttemptOut:
        attempt = await self._repo.get_assessment_attempt(user_id=user_id, attempt_id=attempt_id)
        if attempt is None:
            raise NotFoundError("Assessment attempt not found.")
        defn = await self._repo.get_assessment_definition(
            user_id=user_id, assessment_id=attempt.assessment_id
        )
        if defn is None:
            raise NotFoundError("Assessment definition not found.")
        await self._sync_expiry_if_needed(attempt=attempt, defn=defn)
        return await self._build_attempt_out(attempt=attempt, defn=defn)

    async def autosave_attempt(
        self,
        *,
        user_id: uuid.UUID,
        attempt_id: uuid.UUID,
        payload: AssessmentAutosaveRequest,
    ) -> AssessmentAttemptOut:
        attempt = await self._repo.get_assessment_attempt(user_id=user_id, attempt_id=attempt_id)
        if attempt is None:
            raise NotFoundError("Assessment attempt not found.")
        defn = await self._repo.get_assessment_definition(
            user_id=user_id, assessment_id=attempt.assessment_id
        )
        if defn is None:
            raise NotFoundError("Assessment definition not found.")
        await self._sync_expiry_if_needed(attempt=attempt, defn=defn)
        if attempt.status != "in_progress":
            raise ForbiddenError("Assessment attempt deadline has passed or is already finalized.")

        state = dict(attempt.autosave_state_json or {})
        state[f"{payload.problem_id}:{payload.language}"] = payload.source_code
        attempt.autosave_state_json = state
        await self._session.flush()
        return await self._build_attempt_out(attempt=attempt, defn=defn)

    async def finalize_attempt(
        self, *, user_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> AssessmentAttemptOut:
        attempt = await self._repo.get_assessment_attempt(user_id=user_id, attempt_id=attempt_id)
        if attempt is None:
            raise NotFoundError("Assessment attempt not found.")
        defn = await self._repo.get_assessment_definition(
            user_id=user_id, assessment_id=attempt.assessment_id
        )
        if defn is None:
            raise NotFoundError("Assessment definition not found.")
        if attempt.status == "in_progress":
            final_status = (
                "expired" if _as_utc(attempt.expires_at) < datetime.now(UTC) else "submitted"
            )
            await self._finalize_attempt_record(
                attempt=attempt, defn=defn, final_status=final_status
            )
        return await self._build_attempt_out(attempt=attempt, defn=defn)

    async def get_adaptive_recommendations(
        self, *, user_id: uuid.UUID
    ) -> AdaptiveRecommendationsOut:
        await ensure_coding_catalog_seeded(self._session)
        solved_ids = await self._repo.list_solved_problem_ids(user_id)
        progress_rows = {p.topic_slug: p for p in await self._repo.list_topic_progress(user_id)}
        reports = await SkillsRepository(self._session).list_reports(user_id)

        linked_gaps: list[str] = []
        gap_topics: list[str] = []
        if reports:
            latest = reports[0]
            for item in latest.items:
                if item.evidence_status in {"missing", "weak"}:
                    linked_gaps.append(item.skill_name)
                    norm = item.canonical_slug.lower().replace("-", "_").replace(" ", "_")
                    for key, mapped_topics in _SKILL_TO_CODING_TOPICS.items():
                        if key in norm:
                            gap_topics.extend(mapped_topics)

        recs: list[AdaptiveRecommendationItem] = []
        seen_topics: set[str] = set()

        # Priority 1: Weak/failed practiced DSA topics
        for slug, prog in sorted(progress_rows.items(), key=lambda kv: kv[1].readiness_estimate):
            if (
                prog.total_submissions > 0
                and prog.readiness_estimate < 70.0
                and slug not in seen_topics
            ):
                seen_topics.add(slug)
                cand = await self._find_next_unsolved(topic_slug=slug, solved_ids=solved_ids)
                recs.append(
                    AdaptiveRecommendationItem(
                        topic_slug=slug,
                        problem_id=cand.id if cand else None,
                        problem_title=cand.title if cand else slug.replace("_", " ").title(),
                        difficulty=cand.difficulty if cand else "medium",
                        priority="high",
                        reason=(
                            f"Low readiness ({prog.readiness_estimate}%) with "
                            f"{prog.accepted_submissions}/{prog.total_submissions} "
                            "accepted judged runs."
                        ),
                        evidence_source="coding_submissions",
                    )
                )

        # Priority 2: Skill-gap-linked coding topics from Phase 4
        for slug in gap_topics:
            if slug in seen_topics or len(recs) >= 6:
                continue
            seen_topics.add(slug)
            if slug == "sql":
                recs.append(
                    AdaptiveRecommendationItem(
                        topic_slug="sql",
                        problem_title="SQL Sandbox Join & Window Challenges",
                        difficulty="medium",
                        priority="high",
                        reason=(
                            "Aligned with missing SQL/Database skills in your Skill Gap Report."
                        ),
                        evidence_source="skill_gap_report",
                    )
                )
                continue
            cand = await self._find_next_unsolved(topic_slug=slug, solved_ids=solved_ids)
            if cand is not None:
                recs.append(
                    AdaptiveRecommendationItem(
                        topic_slug=slug,
                        problem_id=cand.id,
                        problem_title=cand.title,
                        difficulty=cand.difficulty,
                        priority="medium",
                        reason=f"Recommended to close skill gap in {slug.replace('_', ' ')}.",
                        evidence_source="skill_gap_report",
                    )
                )

        # Priority 3: Baseline starter topics for beginners with minimal submissions
        for slug in ("arrays", "two_pointers", "hash_tables", "trees", "dp"):
            if slug in seen_topics or len(recs) >= 6:
                continue
            seen_topics.add(slug)
            cand = await self._find_next_unsolved(topic_slug=slug, solved_ids=solved_ids)
            if cand is not None:
                prio: Literal["high", "medium", "low"] = (
                    "medium" if slug in {"arrays", "two_pointers"} else "low"
                )
                recs.append(
                    AdaptiveRecommendationItem(
                        topic_slug=slug,
                        problem_id=cand.id,
                        problem_title=cand.title,
                        difficulty=cand.difficulty,
                        priority=prio,
                        reason=f"Core foundation problem in {slug.replace('_', ' ')} (unsolved).",
                        evidence_source="curriculum_progression",
                    )
                )

        return AdaptiveRecommendationsOut(
            recommendations=recs[:6],
            linked_skill_gaps=linked_gaps[:8],
        )

    async def _find_next_unsolved(
        self, *, topic_slug: str, solved_ids: set[uuid.UUID]
    ) -> CodingProblem | None:
        probs = list(
            (
                await self._session.scalars(
                    select(CodingProblem)
                    .where(
                        CodingProblem.primary_topic_slug == topic_slug,
                        CodingProblem.source_type == "curated",
                    )
                    .order_by(CodingProblem.difficulty.asc())
                )
            ).all()
        )
        for p in probs:
            if p.id not in solved_ids:
                return p
        return probs[0] if probs else None

    async def add_recommendation_to_roadmap(
        self, *, user_id: uuid.UUID, payload: AddToRoadmapRequest
    ) -> AddToRoadmapOut:
        rm_repo = RoadmapRepository(self._session)
        roadmaps = await rm_repo.list_roadmaps(user_id)
        target_id = payload.roadmap_id or (roadmaps[0].id if roadmaps else None)
        if target_id is None:
            raise AppError(
                status_code=400,
                title="NoRoadmapFound",
                detail=(
                    "Create a Personalized Learning Roadmap on the /roadmap page first "
                    "before adding coding practice tasks."
                ),
            )
        today_iso = datetime.now(UTC).date().isoformat()
        task = await RoadmapService(self._session, self._settings).add_task(
            user_id=user_id,
            roadmap_id=target_id,
            payload=LearningTaskCreateRequest(
                task_type="coding_practice",
                skill_slug=payload.topic_slug[:60],
                title=payload.title[:220],
                description=payload.description[:1000]
                or f"Complete targeted coding practice in {payload.topic_slug}.",
                scheduled_date=today_iso,
                week_number=1,
                estimated_minutes=payload.estimated_minutes,
            ),
        )
        return AddToRoadmapOut(
            roadmap_id=target_id,
            task_id=task.id,
            title=task.title,
            message="Added coding practice task directly to your Learning Roadmap.",
        )

    async def get_coding_analytics(self, *, user_id: uuid.UUID) -> CodingAnalyticsOut:
        await ensure_coding_catalog_seeded(self._session)
        topics = await self._repo.list_topics()
        curated = list(
            (
                await self._session.scalars(
                    select(CodingProblem).where(CodingProblem.source_type == "curated")
                )
            ).all()
        )
        solved_ids = await self._repo.list_solved_problem_ids(user_id)
        progress_map = {p.topic_slug: p for p in await self._repo.list_topic_progress(user_id)}
        submissions = await self._repo.list_submissions(user_id=user_id, limit=500)

        judged = [s for s in submissions if s.submission_kind == "submit_judge"]
        accepted_judged = [s for s in judged if s.status == "accepted"]

        lang_counts: dict[str, int] = {}
        for s in submissions:
            lang_counts[s.language] = lang_counts.get(s.language, 0) + 1

        topic_items: list[TopicAnalyticsItem] = []
        for t in topics:
            t_probs = [p for p in curated if p.primary_topic_slug == t.slug]
            t_solved = sum(1 for p in t_probs if p.id in solved_ids)
            prog = progress_map.get(t.slug)
            topic_items.append(
                TopicAnalyticsItem(
                    slug=t.slug,
                    name=t.name,
                    solved=t_solved,
                    total=len(t_probs),
                    accepted_submissions=prog.accepted_submissions if prog else 0,
                    total_submissions=prog.total_submissions if prog else 0,
                    readiness_estimate=prog.readiness_estimate if prog else 0.0,
                )
            )

        diff_items = [
            DifficultyBreakdownItem(
                difficulty=d,
                solved=sum(1 for p in curated if p.difficulty == d and p.id in solved_ids),
                total=sum(1 for p in curated if p.difficulty == d),
            )
            for d in ("easy", "medium", "hard")
        ]

        # Last 14 days activity heatmap from auditable CodingActivityEvent rows
        events = list(
            (
                await self._session.scalars(
                    select(CodingActivityEvent).where(CodingActivityEvent.user_id == user_id)
                )
            ).all()
        )
        day_buckets: dict[str, dict[str, int]] = {}
        today = datetime.now(UTC).date()
        for delta in range(13, -1, -1):
            d_str = (today - timedelta(days=delta)).isoformat()
            day_buckets[d_str] = {"events": 0, "accepted": 0}
        sql_solved = 0
        quizzes_taken = 0
        for ev in events:
            d_str = _as_utc(ev.created_at).date().isoformat()
            if d_str in day_buckets:
                day_buckets[d_str]["events"] += 1
                is_acc = (ev.metadata_json or {}).get("status") == "accepted"
                if is_acc or ev.event_type == "sql_solved":
                    day_buckets[d_str]["accepted"] += 1
            if ev.event_type == "sql_solved":
                sql_solved += 1
            elif ev.event_type == "placement_quiz_evaluated":
                quizzes_taken += 1

        completed_assessments = sum(
            1
            for att in (
                await self._session.scalars(
                    select(AssessmentAttempt).where(
                        AssessmentAttempt.user_id == user_id,
                        AssessmentAttempt.status.in_(["submitted", "expired"]),
                    )
                )
            ).all()
        )

        # Honest overall readiness: 0.0 when no curated problems solved, else weighted across topics
        solved_curated_count = sum(1 for p in curated if p.id in solved_ids)
        overall_readiness = (
            round(
                sum(t.readiness_estimate for t in topic_items) / max(1, len(topic_items)),
                1,
            )
            if solved_curated_count > 0
            else 0.0
        )

        return CodingAnalyticsOut(
            overall_readiness=overall_readiness,
            total_problems_solved=solved_curated_count,
            total_curated_problems=len(curated),
            total_judged_submissions=len(judged),
            accepted_judged_submissions=len(accepted_judged),
            sql_solved_count=sql_solved,
            placement_quizzes_taken=quizzes_taken,
            assessments_completed=completed_assessments,
            language_counts=lang_counts,
            difficulty_breakdown=diff_items,
            topic_mastery=topic_items,
            activity_heatmap=[
                ActivityDayItem(date=k, events=v["events"], accepted=v["accepted"])
                for k, v in day_buckets.items()
            ],
            formula_explanation=(
                "Per-topic readiness = 75% * (unique problems solved / total topic problems) "
                "+ 25% * (accepted / total judged submissions). Viewing problems or running custom "
                "scratch inputs never inflates readiness. Overall readiness averages across all 21 "
                "topics only after at least one verified judged solve and does not predict hiring."
            ),
        )
