"""Service layer for Phase 5 Coding Library, Drafts, Reveal Gate & Submission Judging."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.execution.gateway import CodeExecutionGateway
from app.core.config import Settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.modules.coding.catalog.seeder import ensure_coding_catalog_seeded
from app.modules.coding.judge import evaluate_problem_execution
from app.modules.coding.models import (
    AssessmentSubmission,
    CodingActivityEvent,
    CodingDraft,
    CodingProblem,
    CodingSubmission,
    ExecutionJob,
)
from app.modules.coding.repository import CodingRepository
from app.modules.coding.schemas import (
    CodingProblemDetailOut,
    CodingProblemSummaryOut,
    CodingSubmissionOut,
    CodingTopicOut,
    DraftOut,
    ProblemListOut,
    PublicTestCaseOut,
    RevealSolutionOut,
    RevealSolutionRequest,
    RunCodeRequest,
    SaveDraftRequest,
    SubmitSolutionRequest,
)


def _as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def _format_summary(sub: CodingSubmission) -> str:
    if sub.submission_kind == "run_custom":
        return f"Custom input run finished with status '{sub.status}'."
    pub_tot = len(sub.public_results_json or [])
    pub_pass = sum(1 for r in (sub.public_results_json or []) if r.get("passed"))
    if sub.submission_kind == "run_public":
        return f"Public test run: {pub_pass}/{pub_tot} passed ({sub.status})."
    return (
        f"Judged ({sub.status}): {pub_pass}/{pub_tot} public passed · "
        f"{sub.hidden_passed_count}/{sub.hidden_total_count} hidden passed."
    )


def _to_submission_out(sub: CodingSubmission) -> CodingSubmissionOut:
    return CodingSubmissionOut(
        id=sub.id,
        problem_id=sub.problem_id,
        problem_version_number=sub.problem_version_number,
        assessment_attempt_id=sub.assessment_attempt_id,
        language=sub.language,
        runtime_version=sub.runtime_version,
        source_code=sub.source_code,
        submission_kind=sub.submission_kind,
        status=sub.status,
        public_results_json=list(sub.public_results_json or []),
        hidden_passed_count=sub.hidden_passed_count,
        hidden_total_count=sub.hidden_total_count,
        runtime_ms=sub.runtime_ms,
        memory_kb=sub.memory_kb,
        stdout_excerpt=sub.stdout_excerpt,
        stderr_excerpt=sub.stderr_excerpt,
        compile_error=sub.compile_error,
        summary_text=_format_summary(sub),
        created_at=sub.created_at,
    )


class CodingService:
    """Orchestrates problem browsing, safe reveals, draft autosave & sandboxed judging."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings
        self._repo = CodingRepository(session)

    async def ensure_seeded(self) -> None:
        await ensure_coding_catalog_seeded(self._session)

    async def list_topics(self, *, user_id: uuid.UUID) -> list[CodingTopicOut]:
        await self.ensure_seeded()
        topics = await self._repo.list_topics()
        solved_ids = await self._repo.list_solved_problem_ids(user_id)

        all_probs = list(
            (
                await self._session.scalars(
                    select(CodingProblem).where(
                        or_(
                            CodingProblem.owner_user_id.is_(None),
                            CodingProblem.owner_user_id == user_id,
                        )
                    )
                )
            ).all()
        )
        totals: dict[str, int] = {}
        solved_by_topic: dict[str, int] = {}
        for p in all_probs:
            totals[p.primary_topic_slug] = totals.get(p.primary_topic_slug, 0) + 1
            if p.id in solved_ids:
                solved_by_topic[p.primary_topic_slug] = (
                    solved_by_topic.get(p.primary_topic_slug, 0) + 1
                )

        return [
            CodingTopicOut(
                id=t.id,
                slug=t.slug,
                name=t.name,
                category=t.category,
                sort_order=t.sort_order,
                description=t.description,
                total_problems=totals.get(t.slug, 0),
                solved_problems=solved_by_topic.get(t.slug, 0),
            )
            for t in topics
        ]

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
    ) -> ProblemListOut:
        await self.ensure_seeded()
        rows, total = await self._repo.list_problems(
            user_id=user_id,
            topic=topic,
            difficulty=difficulty,
            q=q,
            source_type=source_type,
            limit=limit,
            offset=offset,
        )
        solved = await self._repo.list_solved_problem_ids(user_id)
        return ProblemListOut(
            items=[
                CodingProblemSummaryOut(
                    id=p.id,
                    slug=p.slug,
                    title=p.title,
                    difficulty=p.difficulty,
                    primary_topic_slug=p.primary_topic_slug,
                    topic_tags=list(p.topic_tags or []),
                    expected_time_complexity=p.expected_time_complexity,
                    expected_space_complexity=p.expected_space_complexity,
                    source_type=p.source_type,
                    verification_status=p.verification_status,
                    is_assessment_eligible=p.is_assessment_eligible,
                    is_solved=p.id in solved,
                )
                for p in rows
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def get_problem_detail(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID
    ) -> CodingProblemDetailOut:
        await self.ensure_seeded()
        prob = await self._repo.get_problem(user_id=user_id, problem_id=problem_id)
        if prob is None:
            raise NotFoundError("Coding problem not found.")
        drafts = await self._repo.list_drafts_for_problem(user_id=user_id, problem_id=prob.id)
        solved = await self._repo.list_solved_problem_ids(user_id)
        public_cases = [tc for tc in prob.test_cases if not tc.is_hidden]
        hidden_count = sum(1 for tc in prob.test_cases if tc.is_hidden)
        starters = {s.language: s.starter_code for s in prob.starters}
        return CodingProblemDetailOut(
            id=prob.id,
            slug=prob.slug,
            title=prob.title,
            difficulty=prob.difficulty,
            primary_topic_slug=prob.primary_topic_slug,
            topic_tags=list(prob.topic_tags or []),
            statement_md=prob.statement_md,
            input_format_md=prob.input_format_md,
            output_format_md=prob.output_format_md,
            constraints_md=prob.constraints_md,
            examples_json=list(prob.examples_json or []),
            expected_time_complexity=prob.expected_time_complexity,
            expected_space_complexity=prob.expected_space_complexity,
            hints_level1_to_4=list(prob.hints_json or [])[:4],
            source_type=prob.source_type,
            verification_status=prob.verification_status,
            is_assessment_eligible=prob.is_assessment_eligible,
            current_version_number=prob.current_version_number,
            starters_by_language=starters,
            public_test_cases=[PublicTestCaseOut.model_validate(tc) for tc in public_cases],
            hidden_test_count=hidden_count,
            drafts=[DraftOut.model_validate(d) for d in drafts],
            is_solved=prob.id in solved,
        )

    async def reveal_reference_solution(
        self,
        *,
        user_id: uuid.UUID,
        problem_id: uuid.UUID,
        payload: RevealSolutionRequest,
    ) -> RevealSolutionOut:
        if not payload.confirm_reveal:
            raise AppError(
                status_code=400,
                title="Confirmation Required",
                detail="Explicit reveal confirmation is required in learning mode.",
            )
        if payload.assessment_attempt_id is not None:
            attempt = await self._repo.get_assessment_attempt(
                user_id=user_id, attempt_id=payload.assessment_attempt_id
            )
            if attempt is None:
                raise NotFoundError("Assessment attempt not found.")
            if attempt.status == "in_progress":
                defn = await self._repo.get_assessment_definition(
                    user_id=user_id, assessment_id=attempt.assessment_id
                )
                if defn is not None and not defn.allow_ai_hints:
                    raise ForbiddenError(
                        "Solution reveals are blocked during scored timed assessments."
                    )

        prob = await self._repo.get_problem(user_id=user_id, problem_id=problem_id)
        if prob is None:
            raise NotFoundError("Coding problem not found.")
        ref = await self._repo.get_reference_solution(
            problem_id=prob.id, language=payload.language
        )
        if ref is None:
            raise NotFoundError("Reference solution not found for this problem.")

        await self._repo.log_activity(
            CodingActivityEvent(
                user_id=user_id,
                event_type="solution_revealed",
                problem_id=prob.id,
                topic_slug=prob.primary_topic_slug,
                language=ref.language,
            )
        )
        await self._session.flush()
        return RevealSolutionOut(
            problem_id=prob.id,
            language=ref.language,
            source_code=ref.source_code,
            editorial_md=prob.editorial_md,
            full_hints=list(prob.hints_json or []),
        )

    async def save_draft(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID, payload: SaveDraftRequest
    ) -> DraftOut:
        prob = await self._repo.get_problem(user_id=user_id, problem_id=problem_id)
        if prob is None:
            raise NotFoundError("Coding problem not found.")
        draft = await self._repo.get_draft(
            user_id=user_id, problem_id=prob.id, language=payload.language
        )
        if draft is None:
            draft = CodingDraft(
                user_id=user_id,
                problem_id=prob.id,
                language=payload.language,
                source_code=payload.source_code,
                custom_stdin=payload.custom_stdin,
            )
            self._session.add(draft)
        else:
            draft.source_code = payload.source_code
            draft.custom_stdin = payload.custom_stdin
            draft.updated_at = datetime.now(UTC)
        await self._session.flush()
        return DraftOut.model_validate(draft)

    async def reset_draft(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID, language: str | None = None
    ) -> None:
        prob = await self._repo.get_problem(user_id=user_id, problem_id=problem_id)
        if prob is None:
            raise NotFoundError("Coding problem not found.")
        await self._repo.delete_draft(user_id=user_id, problem_id=prob.id, language=language)

    async def _resolve_runtime_label(
        self, *, gateway: CodeExecutionGateway, language: str
    ) -> str:
        specs = await gateway.list_runtimes()
        for s in specs:
            if s.language == language:
                return s.version_label
        return language

    async def _refresh_topic_progress(
        self, *, user_id: uuid.UUID, topic_slug: str, is_accepted: bool
    ) -> None:
        prog = await self._repo.get_or_create_topic_progress(
            user_id=user_id, topic_slug=topic_slug
        )
        prog.total_submissions += 1
        if is_accepted:
            prog.accepted_submissions += 1

        topic_probs = list(
            (
                await self._session.scalars(
                    select(CodingProblem.id).where(
                        CodingProblem.primary_topic_slug == topic_slug,
                        CodingProblem.source_type == "curated",
                    )
                )
            ).all()
        )
        attempted = int(
            (
                await self._session.scalar(
                    select(func.count(func.distinct(CodingSubmission.problem_id))).where(
                        CodingSubmission.user_id == user_id,
                        CodingSubmission.problem_id.in_(topic_probs),
                        CodingSubmission.submission_kind == "submit_judge",
                    )
                )
            )
            or 0
        ) if topic_probs else 0
        solved = int(
            (
                await self._session.scalar(
                    select(func.count(func.distinct(CodingSubmission.problem_id))).where(
                        CodingSubmission.user_id == user_id,
                        CodingSubmission.problem_id.in_(topic_probs),
                        CodingSubmission.submission_kind == "submit_judge",
                        CodingSubmission.status == "accepted",
                    )
                )
            )
            or 0
        ) if topic_probs else 0

        prog.attempted_problems = attempted
        prog.solved_problems = solved
        total_in_topic = max(1, len(topic_probs))
        accept_ratio = prog.accepted_submissions / max(1, prog.total_submissions)
        prog.readiness_estimate = round(
            min(100.0, (solved / total_in_topic) * 75.0 + accept_ratio * 25.0),
            1,
        )
        await self._session.flush()

    async def run_code(
        self,
        *,
        user_id: uuid.UUID,
        problem_id: uuid.UUID,
        payload: RunCodeRequest,
        gateway: CodeExecutionGateway,
    ) -> CodingSubmissionOut:
        prob = await self._repo.get_problem(user_id=user_id, problem_id=problem_id)
        if prob is None:
            raise NotFoundError("Coding problem not found.")
        rt_label = await self._resolve_runtime_label(gateway=gateway, language=payload.language)

        verdict = await evaluate_problem_execution(
            gateway=gateway,
            user_id=user_id,
            problem=prob,
            language=payload.language,
            source_code=payload.source_code,
            include_hidden=False,
            custom_stdin=payload.custom_stdin if payload.mode == "custom" else None,
        )
        kind = "run_custom" if payload.mode == "custom" else "run_public"
        sub = CodingSubmission(
            user_id=user_id,
            problem_id=prob.id,
            problem_version_number=prob.current_version_number,
            language=payload.language,
            runtime_version=rt_label,
            source_code=payload.source_code,
            submission_kind=kind,
            status=verdict.status,
            public_results_json=verdict.public_results,
            hidden_passed_count=0,
            hidden_total_count=0,
            runtime_ms=verdict.runtime_ms,
            memory_kb=verdict.memory_kb,
            stdout_excerpt=verdict.stdout_excerpt,
            stderr_excerpt=verdict.stderr_excerpt,
            compile_error=verdict.compile_error,
        )
        jobs = [
            ExecutionJob(
                submission_id=uuid.uuid4(),
                user_id=user_id,
                worker_provider=t["provider"],
                external_token=t["token"],
                status=t["status"],
                exit_code=t["exit_code"],
                wall_time_ms=t["wall_time_ms"],
                memory_kb=t["memory_kb"],
                completed_at=datetime.now(UTC),
            )
            for t in verdict.job_traces
        ]
        created = await self._repo.create_submission(sub, jobs)
        await self._repo.log_activity(
            CodingActivityEvent(
                user_id=user_id,
                event_type=f"submission_{kind}",
                problem_id=prob.id,
                topic_slug=prob.primary_topic_slug,
                language=payload.language,
                metadata_json={"status": verdict.status},
            )
        )
        return _to_submission_out(created)

    async def submit_solution(
        self,
        *,
        user_id: uuid.UUID,
        problem_id: uuid.UUID,
        payload: SubmitSolutionRequest,
        gateway: CodeExecutionGateway,
    ) -> CodingSubmissionOut:
        prob = await self._repo.get_problem(user_id=user_id, problem_id=problem_id)
        if prob is None:
            raise NotFoundError("Coding problem not found.")

        attempt = None
        if payload.assessment_attempt_id is not None:
            attempt = await self._repo.get_assessment_attempt(
                user_id=user_id, attempt_id=payload.assessment_attempt_id
            )
            if attempt is None:
                raise NotFoundError("Assessment attempt not found.")
            if attempt.status != "in_progress":
                raise ForbiddenError("Assessment attempt is already finalized.")
            if _as_utc(attempt.expires_at) < datetime.now(UTC):
                attempt.status = "expired"
                attempt.completed_at = datetime.now(UTC)
                await self._session.flush()
                raise ForbiddenError("Assessment deadline has expired.")
            if not prob.is_assessment_eligible:
                raise ForbiddenError(
                    "Unverified draft problems are disallowed inside scored assessments."
                )

        rt_label = await self._resolve_runtime_label(gateway=gateway, language=payload.language)
        verdict = await evaluate_problem_execution(
            gateway=gateway,
            user_id=user_id,
            problem=prob,
            language=payload.language,
            source_code=payload.source_code,
            include_hidden=True,
        )
        sub = CodingSubmission(
            user_id=user_id,
            problem_id=prob.id,
            problem_version_number=prob.current_version_number,
            assessment_attempt_id=attempt.id if attempt else None,
            language=payload.language,
            runtime_version=rt_label,
            source_code=payload.source_code,
            submission_kind="submit_judge",
            status=verdict.status,
            public_results_json=verdict.public_results,
            hidden_passed_count=verdict.hidden_passed_count,
            hidden_total_count=verdict.hidden_total_count,
            runtime_ms=verdict.runtime_ms,
            memory_kb=verdict.memory_kb,
            stdout_excerpt=verdict.stdout_excerpt,
            stderr_excerpt=verdict.stderr_excerpt,
            compile_error=verdict.compile_error,
        )
        jobs = [
            ExecutionJob(
                submission_id=uuid.uuid4(),
                user_id=user_id,
                worker_provider=t["provider"],
                external_token=t["token"],
                status=t["status"],
                exit_code=t["exit_code"],
                wall_time_ms=t["wall_time_ms"],
                memory_kb=t["memory_kb"],
                completed_at=datetime.now(UTC),
            )
            for t in verdict.job_traces
        ]
        created = await self._repo.create_submission(sub, jobs)
        if attempt is not None:
            self._session.add(
                AssessmentSubmission(
                    attempt_id=attempt.id,
                    user_id=user_id,
                    problem_id=prob.id,
                    submission_id=created.id,
                    is_accepted=created.status == "accepted",
                )
            )
        await self._refresh_topic_progress(
            user_id=user_id,
            topic_slug=prob.primary_topic_slug,
            is_accepted=created.status == "accepted",
        )
        await self._repo.log_activity(
            CodingActivityEvent(
                user_id=user_id,
                event_type="submission_judged",
                problem_id=prob.id,
                topic_slug=prob.primary_topic_slug,
                language=payload.language,
                metadata_json={"status": verdict.status},
            )
        )
        return _to_submission_out(created)

    async def list_submissions(
        self, *, user_id: uuid.UUID, problem_id: uuid.UUID | None = None
    ) -> list[CodingSubmissionOut]:
        rows = await self._repo.list_submissions(user_id=user_id, problem_id=problem_id)
        return [_to_submission_out(r) for r in rows]

    async def get_submission(
        self, *, user_id: uuid.UUID, submission_id: uuid.UUID
    ) -> CodingSubmissionOut:
        sub = await self._repo.get_submission(user_id=user_id, submission_id=submission_id)
        if sub is None:
            raise NotFoundError("Coding submission not found.")
        return _to_submission_out(sub)

    async def delete_submission(
        self, *, user_id: uuid.UUID, submission_id: uuid.UUID
    ) -> None:
        sub = await self._repo.get_submission(user_id=user_id, submission_id=submission_id)
        if sub is None:
            raise NotFoundError("Coding submission not found.")
        await self._repo.delete_submission(sub)
