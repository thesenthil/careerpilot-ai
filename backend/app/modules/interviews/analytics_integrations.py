"""Phase 6F Readiness Analytics, Self-Confidence & Cross-Module Coaching Integrations."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.modules.coding.catalog.seeder import ensure_coding_catalog_seeded
from app.modules.coding.models import CodingProblem, SQLChallenge
from app.modules.coding.sql_engine import ensure_sql_challenges_seeded
from app.modules.interviews.evaluation_memory import recompute_session_report
from app.modules.interviews.models import (
    InterviewReport,
    InterviewSession,
    InterviewTurn,
)
from app.modules.interviews.repository import InterviewCatalogRepository, InterviewSessionRepository
from app.modules.interviews.schemas import (
    AddInterviewCoachingToRoadmapOut,
    AddInterviewCoachingToRoadmapRequest,
    CategoryReadinessItem,
    InterviewAnalyticsOut,
    LanguageUsageItem,
    PostInterviewCoachingOut,
    RecommendedCodingItem,
    RecommendedResourceItem,
    RecommendedSQLItem,
    RoadmapTaskSuggestionOut,
    SessionConfidenceOut,
    SessionTrendItem,
)
from app.modules.roadmap.models import LearningResource
from app.modules.roadmap.resources_projects_service import ResourceLibraryService
from app.modules.roadmap.schemas import LearningTaskCreateRequest, RoadmapCreateRequest
from app.modules.roadmap.service import RoadmapService
from app.modules.skills.repository import SkillsRepository

_SCORING_FORMULAS: dict[str, str] = {
    "technical_readiness_est": (
        "Mean of completed technical-turn session scores (concept coverage 55% + depth & accuracy "
        "rubric 45%). Equals 0.0 when no completed technical turns exist."
    ),
    "behavioral_star_est": (
        "Mean of completed HR/behavioral/communication turn rubric scores evaluating Situation, "
        "Task, Action, and unfabricated Result clarity."
    ),
    "communication_pacing_est": (
        "Mean of completed communication estimates combining answer clarity, concept organization, "
        "and objective word count/WPM pacing where speech duration was measured."
    ),
    "topic_coverage_pct": (
        "Mean per-session percentage of planned questions answered without skipping, paired with "
        "unique catalog categories practiced."
    ),
    "self_reported_confidence_avg": (
        "Strictly separate mean of learner's explicit 1-to-5 post-interview self-ratings; never "
        "blended into rubric or technical scores."
    ),
}

_LIMITATIONS_NOTICE = (
    "Scores reflect practice rubric coverage & pacing on simulated sessions only. They never "
    "predict actual employer hiring odds and exclude emotion or biometric voice scoring."
)

_PROGRESS_WARNING = (
    "Adding coaching tasks to your Learning Roadmap or checking them off reflects self-paced "
    "study intent only and does not verify skill mastery or alter Application Tracker status."
)


def _tokenize(text: str) -> set[str]:
    clean = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return {tok for tok in clean.split() if len(tok) >= 2}


async def build_interview_analytics(
    *, db: AsyncSession, user_id: uuid.UUID
) -> InterviewAnalyticsOut:
    """Aggregate strictly user-owned, non-inflated interview metrics & trends."""
    cat_repo = InterviewCatalogRepository(db)
    total_cats = len(await cat_repo.list_categories_with_counts(user_id=user_id))
    if total_cats == 0:
        total_cats = 31

    sessions: list[InterviewSession] = list(
        (
            await db.scalars(
                select(InterviewSession)
                .options(
                    selectinload(InterviewSession.turns).selectinload(InterviewTurn.evaluation),
                    selectinload(InterviewSession.turns).selectinload(InterviewTurn.speech_metric),
                )
                .where(InterviewSession.user_id == user_id)
                .order_by(InterviewSession.created_at.desc())
                .limit(200)
            )
        ).all()
    )
    reports = list(
        (
            await db.scalars(
                select(InterviewReport).where(InterviewReport.user_id == user_id)
            )
        ).all()
    )
    report_by_session: dict[uuid.UUID, InterviewReport] = {r.session_id: r for r in reports}

    completed = [s for s in sessions if s.status == "completed"]
    answered_turns = []
    mode_counts = {"text": 0, "voice": 0}
    lang_sessions: dict[str, int] = defaultdict(int)
    lang_turns: dict[str, int] = defaultdict(int)
    cat_scores: dict[str, list[float]] = defaultdict(list)

    wpm_values: list[float] = []
    total_fillers = 0
    speech_turns_measured = 0

    for sess in sessions:
        mode_key = "voice" if sess.mode == "voice" else "text"
        mode_counts[mode_key] += 1
        lang_sessions[sess.language] += 1
        for turn in sorted(sess.turns, key=lambda t: t.turn_index):
            if not turn.candidate_answer_text.strip() or turn.is_skipped:
                continue
            answered_turns.append(turn)
            lang_turns[sess.language] += 1
            if turn.evaluation is not None:
                cat_scores[turn.question_category].append(float(turn.evaluation.overall_score_est))
            if turn.speech_metric is not None:
                total_fillers += int(turn.speech_metric.filler_word_count or 0)
                if turn.speech_metric.estimated_wpm is not None:
                    wpm_values.append(float(turn.speech_metric.estimated_wpm))
                    speech_turns_measured += 1

    # Separated score aggregation across completed sessions (never inflated above observed scores)
    tech_vals: list[float] = []
    beh_vals: list[float] = []
    comm_vals: list[float] = []
    cov_vals: list[float] = []
    conf_vals: list[int] = []
    trend_items: list[SessionTrendItem] = []

    for sess in sorted(completed, key=lambda s: s.created_at):
        rep = report_by_session.get(sess.id)
        if rep is None:
            continue
        has_tech = any(
            t.evaluation is not None
            and t.question_category not in ("hr", "behavioral", "communication")
            and not t.is_skipped
            for t in sess.turns
        )
        has_beh = any(
            t.evaluation is not None
            and t.question_category in ("hr", "behavioral", "communication")
            and not t.is_skipped
            for t in sess.turns
        )
        if has_tech or rep.technical_score_est > 0:
            tech_vals.append(float(rep.technical_score_est))
        if has_beh or rep.behavioral_score_est > 0:
            beh_vals.append(float(rep.behavioral_score_est))
        if rep.communication_score_est > 0:
            comm_vals.append(float(rep.communication_score_est))
        cov_vals.append(float(rep.topic_coverage_pct))
        if rep.self_reported_confidence is not None:
            conf_vals.append(int(rep.self_reported_confidence))
        trend_items.append(
            SessionTrendItem(
                session_id=sess.id,
                date=sess.created_at.date().isoformat(),
                target_role=sess.target_role,
                interview_type=sess.interview_type,
                mode=sess.mode,
                technical_score_est=round(float(rep.technical_score_est), 1),
                behavioral_score_est=round(float(rep.behavioral_score_est), 1),
                communication_score_est=round(float(rep.communication_score_est), 1),
                self_reported_confidence=rep.self_reported_confidence,
            )
        )

    cat_rows = [
        CategoryReadinessItem(
            category=cat,
            answered_turns=len(vals),
            avg_score_est=round(sum(vals) / len(vals), 1),
            latest_score_est=round(vals[-1], 1),
            topic_coverage_pct=round(min(100.0, (len(vals) / 3.0) * 100.0), 1),
        )
        for cat, vals in sorted(
            cat_scores.items(), key=lambda kv: (-len(kv[1]), kv[0])
        )
    ]

    lang_rows = [
        LanguageUsageItem(
            language=lang,
            session_count=cnt,
            answered_turns=lang_turns.get(lang, 0),
        )
        for lang, cnt in sorted(lang_sessions.items())
    ]

    if not completed:
        next_rec = (
            "Complete at least one mock or guided interview session to unlock separated technical, "
            "behavioral, communication, and follow-up coaching recommendations."
        )
    elif cat_rows:
        weakest_cat = min(cat_rows, key=lambda c: c.avg_score_est)
        next_rec = (
            f"Lowest practice rubric average is '{weakest_cat.category}' "
            f"({weakest_cat.avg_score_est}/100 across {weakest_cat.answered_turns} turns). "
            "Open the session Coaching drawer to add targeted coding/SQL/study tasks."
        )
    else:
        next_rec = "Review your completed interview transcripts and practice another focus area."

    return InterviewAnalyticsOut(
        total_sessions=len(sessions),
        completed_sessions=len(completed),
        total_answered_turns=len(answered_turns),
        technical_readiness_est=round(sum(tech_vals) / len(tech_vals), 1) if tech_vals else 0.0,
        behavioral_star_est=round(sum(beh_vals) / len(beh_vals), 1) if beh_vals else 0.0,
        communication_pacing_est=round(sum(comm_vals) / len(comm_vals), 1) if comm_vals else 0.0,
        topic_coverage_pct=round(sum(cov_vals) / len(cov_vals), 1) if cov_vals else 0.0,
        self_reported_confidence_avg=(
            round(sum(conf_vals) / len(conf_vals), 2) if conf_vals else None
        ),
        distinct_categories_practiced=len(cat_scores),
        total_categories=total_cats,
        avg_wpm=round(sum(wpm_values) / len(wpm_values), 1) if wpm_values else None,
        total_fillers=total_fillers,
        speech_turns_measured=speech_turns_measured,
        mode_breakdown=mode_counts,
        language_breakdown=lang_rows,
        category_breakdown=cat_rows,
        recent_trend=trend_items[-12:],
        scoring_formulas=dict(_SCORING_FORMULAS),
        limitations_notice=_LIMITATIONS_NOTICE,
        next_recommendation=next_rec,
    )


async def update_session_confidence(
    *,
    db: AsyncSession,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    confidence: int,
) -> SessionConfidenceOut:
    """Persist user's 1..5 self-confidence rating cleanly separated from rubric scores."""
    repo = InterviewSessionRepository(db)
    sess = await repo.get_session(user_id=user_id, session_id=session_id)
    if sess is None:
        raise NotFoundError("Interview session not found.")
    if sess.status != "completed":
        raise AppError(
            status_code=400,
            title="SessionNotCompleted",
            detail=(
                "Complete the interview session before saving a post-interview "
                "self-confidence rating."
            ),
        )
    rep = await repo.get_report(user_id=user_id, session_id=session_id)
    if rep is None:
        rep = await recompute_session_report(db=db, user_id=user_id, session_id=session_id)
    if rep is None:
        rep = InterviewReport(
            session_id=session_id,
            user_id=user_id,
            summary_md="Completed interview session.",
            technical_score_est=0.0,
            behavioral_score_est=0.0,
            communication_score_est=0.0,
            topic_coverage_pct=0.0,
        )
        db.add(rep)
    rep.self_reported_confidence = confidence
    await db.flush()
    return SessionConfidenceOut(
        session_id=session_id,
        self_reported_confidence=confidence,
        note=(
            "Saved separately from objective rubric scores; self-confidence never inflates "
            "technical or behavioral estimates."
        ),
    )


async def build_post_interview_coaching(
    *,
    db: AsyncSession,
    settings: Settings,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
) -> PostInterviewCoachingOut:
    """Link missed interview concepts & weak areas to Coding, SQL, Resources & Roadmap."""
    repo = InterviewSessionRepository(db)
    sess = await repo.get_session(user_id=user_id, session_id=session_id)
    if sess is None:
        raise NotFoundError("Interview session not found.")
    if sess.session_mode == "assessment" and sess.status != "completed":
        raise ForbiddenError(
            "Post-interview coaching and missed-concept hints stay locked until the timed "
            "assessment session is completed."
        )

    rep = await repo.get_report(user_id=user_id, session_id=session_id)
    if rep is None and sess.status == "completed":
        rep = await recompute_session_report(db=db, user_id=user_id, session_id=session_id)

    await ensure_coding_catalog_seeded(db)
    await ensure_sql_challenges_seeded(db)
    await ResourceLibraryService(db).ensure_seeded()

    missed_concepts: list[str] = list(rep.missed_concepts_json or []) if rep else []
    weak_cats: list[str] = []
    star_tips: list[str] = []
    query_tokens: set[str] = set()

    for turn in sess.turns:
        if turn.is_skipped:
            continue
        if turn.evaluation is not None:
            for mc in turn.evaluation.missing_concepts_json:
                if mc not in missed_concepts:
                    missed_concepts.append(mc)
                query_tokens |= _tokenize(mc)
            if turn.evaluation.overall_score_est < 75.0:
                if turn.question_category not in weak_cats:
                    weak_cats.append(turn.question_category)
                query_tokens |= _tokenize(turn.question_category)
            if turn.question_category in ("behavioral", "hr") and (
                turn.evaluation.overall_score_est < 75.0
            ):
                tip = (
                    f"Strengthen STAR measurable Result & individual Action on: "
                    f"{turn.question_text[:75]}"
                )
                if tip not in star_tips:
                    star_tips.append(tip)

    for mc in missed_concepts:
        query_tokens |= _tokenize(mc)
    query_tokens |= _tokenize(sess.target_role) | _tokenize(sess.interview_type)

    # Phase 4 Skill Gap overlap lookup (gracefully empty if user has no reports)
    skill_reports = await SkillsRepository(db).list_reports(user_id)
    skill_overlaps: list[str] = []
    if skill_reports:
        for item in skill_reports[0].items:
            if item.evidence_status != "evidence_supported":
                item_toks = _tokenize(item.skill_name) | _tokenize(item.canonical_slug)
                if (item_toks & query_tokens) or item.canonical_slug in weak_cats:
                    skill_overlaps.append(item.skill_name)
                    query_tokens |= item_toks

    # Phase 5 Verified Coding Problem recommendations
    coding_rows = list(
        (
            await db.scalars(
                select(CodingProblem).where(
                    CodingProblem.source_type == "curated",
                    CodingProblem.verification_status == "verified",
                )
            )
        ).all()
    )
    scored_coding: list[tuple[int, CodingProblem]] = []
    for prob in coding_rows:
        ptoks = _tokenize(prob.primary_topic_slug) | _tokenize(prob.title)
        for tag in prob.topic_tags or []:
            ptoks |= _tokenize(tag)
        overlap = len(ptoks & query_tokens)
        if overlap > 0 or prob.primary_topic_slug in weak_cats:
            bonus = 2 if prob.primary_topic_slug in weak_cats else 0
            scored_coding.append((overlap + bonus, prob))
    scored_coding.sort(key=lambda pair: (-pair[0], pair[1].difficulty, pair[1].slug))
    if not scored_coding and coding_rows:
        scored_coding = [(1, p) for p in coding_rows[:3]]

    coding_recs = [
        RecommendedCodingItem(
            slug=p.slug,
            title=p.title,
            difficulty=p.difficulty,
            topic=p.primary_topic_slug,
            reason=(
                f"Targets '{p.primary_topic_slug}' related to missed/practiced session concepts."
            ),
            url_path=f"/coding?problem={p.slug}",
        )
        for _score, p in scored_coding[:4]
    ]

    # Phase 5 Isolated SQL Sandbox challenge recommendations
    sql_rows = list(
        (await db.scalars(select(SQLChallenge).order_by(SQLChallenge.sort_order))).all()
    )
    scored_sql: list[tuple[int, SQLChallenge]] = []
    sql_relevant = (
        {"sql", "dbms", "join", "joins", "database", "query", "index", "postgres"} & query_tokens
    ) or sess.interview_type == "sql_database"
    for ch in sql_rows:
        stoks = _tokenize(ch.category) | _tokenize(ch.title) | {"sql"}
        score = len(stoks & query_tokens) + (2 if sql_relevant else 0)
        scored_sql.append((score, ch))
    scored_sql.sort(key=lambda pair: (-pair[0], pair[1].sort_order))
    sql_recs = [
        RecommendedSQLItem(
            slug=ch.slug,
            title=ch.title,
            difficulty=ch.difficulty,
            category=ch.category,
            reason=(
                "Practice read-only SQL queries in the isolated SQLite practice sandbox."
            ),
            url_path=f"/coding?tab=sql&challenge={ch.slug}",
        )
        for _sc, ch in scored_sql[: (3 if sql_relevant else 2)]
    ]

    # Phase 4 Free Curated LearningResource recommendations
    res_rows = list((await db.scalars(select(LearningResource))).all())
    scored_res: list[tuple[int, LearningResource]] = []
    for res in res_rows:
        rtoks = _tokenize(res.title) | _tokenize(res.category)
        for tg in res.skill_tags or []:
            rtoks |= _tokenize(tg)
        score = len(rtoks & query_tokens)
        if score > 0 or res.access_model == "fully_free":
            scored_res.append((score * 3 + (1 if res.access_model == "fully_free" else 0), res))
    scored_res.sort(key=lambda pair: (-pair[0], pair[1].slug))
    resource_recs = [
        RecommendedResourceItem(
            slug=r.slug,
            title=r.title,
            provider_name=r.provider_name,
            url=r.url,
            access_model=r.access_model,
            reason=f"Verified {r.access_model.replace('_', ' ')} resource ({r.category}).",
        )
        for _sc, r in scored_res[:4]
    ]

    # Actionable Roadmap task suggestions
    suggestions: list[RoadmapTaskSuggestionOut] = []
    for cat in weak_cats[:2]:
        suggestions.append(
            RoadmapTaskSuggestionOut(
                title=f"Interview Revision: Practice {cat} core concepts",
                skill_slug=cat[:60],
                task_type="interview_prep",
                estimated_minutes=45,
                description=(
                    f"Review missed interview concepts ({', '.join(missed_concepts[:3]) or cat}) "
                    "and answer 3 structured prompts aloud."
                ),
                reason=f"Category average below 75/100 in session for {sess.target_role}.",
            )
        )
    if coding_recs:
        top_c = coding_recs[0]
        suggestions.append(
            RoadmapTaskSuggestionOut(
                title=f"Coding Logic Drill: {top_c.title}",
                skill_slug=top_c.topic[:60],
                task_type="interview_prep",
                estimated_minutes=40,
                description=(
                    f"Solve or explain '{top_c.title}' ({top_c.difficulty}) with time/space "
                    "complexity justification in /coding."
                ),
                reason="Aligns problem-solving depth with interview weak topics.",
            )
        )
    if not suggestions:
        suggestions.append(
            RoadmapTaskSuggestionOut(
                title=f"Follow-up Mock Interview: {sess.target_role}",
                skill_slug=(weak_cats[0] if weak_cats else sess.interview_type)[:60],
                task_type="interview_prep",
                estimated_minutes=30,
                description="Run a focused follow-up practice session to consolidate retention.",
                reason="Builds consistent structured interview communication.",
            )
        )

    next_type = (
        f"Run a focused '{weak_cats[0]}' drill next."
        if weak_cats
        else f"Step up to a harder '{sess.interview_type}' panel or system design round."
    )

    if rep is not None:
        rep.star_improvements_json = star_tips[:5]
        rep.suggested_coding_slugs_json = [c.slug for c in coding_recs]
        rep.suggested_sql_slugs_json = [s.slug for s in sql_recs]
        rep.recommended_resources_json = [
            {"slug": r.slug, "title": r.title, "url": r.url} for r in resource_recs
        ]
        rep.suggested_next_interview = next_type[:240]
        await db.flush()

    return PostInterviewCoachingOut(
        session_id=sess.id,
        target_role=sess.target_role,
        interview_type=sess.interview_type,
        technical_score_est=round(float(rep.technical_score_est), 1) if rep else 0.0,
        behavioral_score_est=round(float(rep.behavioral_score_est), 1) if rep else 0.0,
        communication_score_est=round(float(rep.communication_score_est), 1) if rep else 0.0,
        self_reported_confidence=rep.self_reported_confidence if rep else None,
        weak_categories=weak_cats,
        missed_concepts=missed_concepts[:10],
        star_improvements=star_tips,
        skill_gap_overlaps=skill_overlaps[:6],
        coding_recommendations=coding_recs,
        sql_recommendations=sql_recs,
        resource_recommendations=resource_recs,
        roadmap_task_suggestions=suggestions[:4],
        suggested_next_interview=next_type,
        application_id=sess.application_id,
        progress_warning=_PROGRESS_WARNING,
        limitations_notice=_LIMITATIONS_NOTICE,
    )


async def add_interview_coaching_to_roadmap(
    *,
    db: AsyncSession,
    settings: Settings,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    payload: AddInterviewCoachingToRoadmapRequest,
) -> AddInterviewCoachingToRoadmapOut:
    """Explicitly insert an uncompleted study task into the user's Learning Roadmap."""
    sess = await InterviewSessionRepository(db).get_session(
        user_id=user_id, session_id=session_id
    )
    if sess is None:
        raise NotFoundError("Interview session not found.")

    rm_service = RoadmapService(db, settings)
    roadmaps = await rm_service.list_roadmaps(user_id=user_id)
    target_rm = None
    created_default = False
    if payload.roadmap_id is not None:
        target_rm = await rm_service.get_roadmap(user_id=user_id, roadmap_id=payload.roadmap_id)
    elif roadmaps:
        target_rm = next((r for r in roadmaps if r.status == "active"), roadmaps[0])
    else:
        target_rm = await rm_service.create_roadmap(
            user_id=user_id,
            payload=RoadmapCreateRequest(
                title=f"{sess.target_role} Interview Follow-Up Plan"[:190],
                target_role=sess.target_role[:150] or "Software Engineer",
                duration_days=30,
                daily_minutes=60,
                weekly_days=5,
                use_ai=False,
            ),
        )
        created_default = True

    sched = (
        payload.scheduled_date.strip()
        if payload.scheduled_date and payload.scheduled_date.strip()
        else datetime.now(UTC).date().isoformat()
    )
    task = await rm_service.add_task(
        user_id=user_id,
        roadmap_id=target_rm.id,
        payload=LearningTaskCreateRequest(
            task_type="interview_prep",
            skill_slug=payload.skill_slug.strip()[:80] or "interview-prep",
            title=payload.title.strip()[:220],
            description=(
                payload.description.strip()
                or f"Follow-up preparation task from interview session for {sess.target_role}."
            )[:1100],
            scheduled_date=sched,
            week_number=1,
            estimated_minutes=payload.estimated_minutes,
        ),
    )
    msg = (
        f"Created roadmap '{target_rm.title}' and added pending study task."
        if created_default
        else f"Added pending task directly to roadmap '{target_rm.title}'."
    )
    return AddInterviewCoachingToRoadmapOut(
        roadmap_id=target_rm.id,
        roadmap_title=target_rm.title,
        task_id=task.id,
        title=task.title,
        task_status=task.status,
        message=msg,
        progress_warning=_PROGRESS_WARNING,
    )
