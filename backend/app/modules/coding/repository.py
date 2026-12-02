"""User-scoped async repository for Phase 5 Coding Prep models (zero IDOR)."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.coding.models import (
    AssessmentAttempt,
    AssessmentDefinition,
    CodingActivityEvent,
    CodingDraft,
    CodingHintHistory,
    CodingProblem,
    CodingReviewReport,
    CodingSubmission,
    CodingTopic,
    ExecutionJob,
    ProblemReferenceSolution,
    TopicProgress,
)


class CodingRepository:
    """Enforces user_id ownership across drafts, submissions, attempts, and custom exercises."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_topics(self) -> list[CodingTopic]:
        stmt = select(CodingTopic).order_by(CodingTopic.sort_order.asc())
        return list((await self._session.scalars(stmt)).all())

    async def list_problems(
        self,
        *,
        user_id: uuid.UUID,
        topic: str | None = None,
        difficulty: str | None = None,
        q: str | None = None,
        source_type: str | None = None,
        limit: int = 30,
        offset: int = 0,
    ) -> tuple[list[CodingProblem], int]:
        conds = [
            or_(
                CodingProblem.owner_user_id.is_(None),
                CodingProblem.owner_user_id == user_id,
            )
        ]
        if topic:
            conds.append(CodingProblem.primary_topic_slug == topic.strip().lower())
        if difficulty:
            conds.append(CodingProblem.difficulty == difficulty.strip().lower())
        if source_type:
            conds.append(CodingProblem.source_type == source_type.strip().lower())
        if q and q.strip():
            like = f"%{q.strip().lower()}%"
            conds.append(
                or_(
                    func.lower(CodingProblem.title).like(like),
                    func.lower(CodingProblem.slug).like(like),
                )
            )

        count_stmt = select(func.count()).select_from(CodingProblem).where(*conds)
        total = int((await self._session.scalar(count_stmt)) or 0)
        stmt = (
            select(CodingProblem)
            .where(*conds)
            .order_by(CodingProblem.difficulty.asc(), CodingProblem.title.asc())
            .offset(offset)
            .limit(limit)
        )
        rows = list((await self._session.scalars(stmt)).all())
        return rows, total

    async def get_problem(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID
    ) -> CodingProblem | None:
        stmt = (
            select(CodingProblem)
            .where(
                CodingProblem.id == problem_id,
                or_(
                    CodingProblem.owner_user_id.is_(None),
                    CodingProblem.owner_user_id == user_id,
                ),
            )
            .options(
                selectinload(CodingProblem.starters),
                selectinload(CodingProblem.test_cases),
            )
            .execution_options(populate_existing=True)
        )
        return await self._session.scalar(stmt)

    async def get_reference_solution(
        self, *, problem_id: uuid.UUID, language: str
    ) -> ProblemReferenceSolution | None:
        stmt = select(ProblemReferenceSolution).where(
            ProblemReferenceSolution.problem_id == problem_id,
            ProblemReferenceSolution.language == language,
        )
        if res := await self._session.scalar(stmt):
            return res
        return await self._session.scalar(
            select(ProblemReferenceSolution).where(
                ProblemReferenceSolution.problem_id == problem_id
            )
        )

    async def list_drafts_for_problem(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID
    ) -> list[CodingDraft]:
        stmt = select(CodingDraft).where(
            CodingDraft.user_id == user_id, CodingDraft.problem_id == problem_id
        )
        return list((await self._session.scalars(stmt)).all())

    async def get_draft(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID, language: str
    ) -> CodingDraft | None:
        stmt = select(CodingDraft).where(
            CodingDraft.user_id == user_id,
            CodingDraft.problem_id == problem_id,
            CodingDraft.language == language,
        )
        return await self._session.scalar(stmt)

    async def delete_draft(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID, language: str | None = None
    ) -> None:
        conds = [CodingDraft.user_id == user_id, CodingDraft.problem_id == problem_id]
        if language:
            conds.append(CodingDraft.language == language)
        await self._session.execute(delete(CodingDraft).where(*conds))
        await self._session.flush()

    async def create_submission(
        self, submission: CodingSubmission, jobs: list[ExecutionJob]
    ) -> CodingSubmission:
        self._session.add(submission)
        await self._session.flush()
        for j in jobs:
            j.submission_id = submission.id
            self._session.add(j)
        await self._session.flush()
        return submission

    async def list_submissions(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID | None = None, limit: int = 40
    ) -> list[CodingSubmission]:
        stmt = select(CodingSubmission).where(CodingSubmission.user_id == user_id)
        if problem_id is not None:
            stmt = stmt.where(CodingSubmission.problem_id == problem_id)
        stmt = stmt.order_by(CodingSubmission.created_at.desc()).limit(limit)
        return list((await self._session.scalars(stmt)).all())

    async def get_submission(
        self, *, user_id: uuid.UUID, submission_id: uuid.UUID
    ) -> CodingSubmission | None:
        stmt = select(CodingSubmission).where(
            CodingSubmission.id == submission_id, CodingSubmission.user_id == user_id
        )
        return await self._session.scalar(stmt)

    async def delete_submission(self, submission: CodingSubmission) -> None:
        await self._session.delete(submission)
        await self._session.flush()

    async def list_solved_problem_ids(self, user_id: uuid.UUID) -> set[uuid.UUID]:
        stmt = select(CodingSubmission.problem_id).where(
            CodingSubmission.user_id == user_id,
            CodingSubmission.submission_kind == "submit_judge",
            CodingSubmission.status == "accepted",
        )
        return set((await self._session.scalars(stmt)).all())

    async def get_or_create_topic_progress(
        self, *, user_id: uuid.UUID, topic_slug: str
    ) -> TopicProgress:
        row = await self._session.scalar(
            select(TopicProgress).where(
                TopicProgress.user_id == user_id, TopicProgress.topic_slug == topic_slug
            )
        )
        if row is not None:
            return row
        row = TopicProgress(user_id=user_id, topic_slug=topic_slug)
        self._session.add(row)
        await self._session.flush()
        return row

    async def list_topic_progress(self, user_id: uuid.UUID) -> list[TopicProgress]:
        stmt = select(TopicProgress).where(TopicProgress.user_id == user_id)
        return list((await self._session.scalars(stmt)).all())

    async def log_activity(self, ev: CodingActivityEvent) -> None:
        self._session.add(ev)
        await self._session.flush()

    async def get_assessment_attempt(
        self, *, user_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> AssessmentAttempt | None:
        stmt = select(AssessmentAttempt).where(
            AssessmentAttempt.id == attempt_id, AssessmentAttempt.user_id == user_id
        )
        return await self._session.scalar(stmt)

    async def get_assessment_definition(
        self, *, user_id: uuid.UUID, assessment_id: uuid.UUID
    ) -> AssessmentDefinition | None:
        stmt = select(AssessmentDefinition).where(
            AssessmentDefinition.id == assessment_id,
            or_(
                AssessmentDefinition.user_id.is_(None),
                AssessmentDefinition.user_id == user_id,
            ),
        )
        return await self._session.scalar(stmt)

    async def has_locked_active_assessment_for_problem(
        self,
        *,
        user_id: uuid.UUID,
        problem_id: uuid.UUID,
        assessment_attempt_id: uuid.UUID | None = None,
    ) -> bool:
        """True if user is actively in a timed assessment with allow_ai_hints=False."""
        if assessment_attempt_id is not None:
            attempt = await self.get_assessment_attempt(
                user_id=user_id, attempt_id=assessment_attempt_id
            )
            if attempt is not None and attempt.status == "in_progress":
                defn = await self.get_assessment_definition(
                    user_id=user_id, assessment_id=attempt.assessment_id
                )
                if defn is not None and not defn.allow_ai_hints:
                    return True

        active_attempts = list(
            (
                await self._session.scalars(
                    select(AssessmentAttempt).where(
                        AssessmentAttempt.user_id == user_id,
                        AssessmentAttempt.status == "in_progress",
                    )
                )
            ).all()
        )
        pid_str = str(problem_id)
        for att in active_attempts:
            defn = await self.get_assessment_definition(
                user_id=user_id, assessment_id=att.assessment_id
            )
            if defn is None or defn.allow_ai_hints:
                continue
            assigned_ids = {
                str(p)
                for p in [
                    *(defn.problem_ids_json or []),
                    *((att.results_summary_json or {}).get("problem_ids", [])),
                ]
            }
            if pid_str in assigned_ids:
                return True
        return False

    async def list_hints(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID
    ) -> list[CodingHintHistory]:
        stmt = (
            select(CodingHintHistory)
            .where(
                CodingHintHistory.user_id == user_id,
                CodingHintHistory.problem_id == problem_id,
            )
            .order_by(CodingHintHistory.created_at.desc())
            .limit(25)
        )
        return list((await self._session.scalars(stmt)).all())

    async def create_hint(self, hint: CodingHintHistory) -> CodingHintHistory:
        self._session.add(hint)
        await self._session.flush()
        return hint

    async def list_reviews(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID
    ) -> list[CodingReviewReport]:
        stmt = (
            select(CodingReviewReport)
            .where(
                CodingReviewReport.user_id == user_id,
                CodingReviewReport.problem_id == problem_id,
            )
            .order_by(CodingReviewReport.created_at.desc())
            .limit(20)
        )
        return list((await self._session.scalars(stmt)).all())

    async def create_review(self, report: CodingReviewReport) -> CodingReviewReport:
        self._session.add(report)
        await self._session.flush()
        return report

    async def create_problem_record(self, problem: CodingProblem) -> CodingProblem:
        self._session.add(problem)
        await self._session.flush()
        return problem
