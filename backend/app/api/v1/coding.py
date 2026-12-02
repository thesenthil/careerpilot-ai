"""Coding Interview Prep API endpoints (Runtimes, Catalog, Drafts, Run & Judge)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.execution import CodeExecutionGateway, Judge0ExecutionGateway
from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.coding.ai_mentor import CodingMentorService
from app.modules.coding.assessments_analytics import AssessmentAnalyticsService
from app.modules.coding.placement import PlacementService
from app.modules.coding.schemas import (
    AdaptiveRecommendationsOut,
    AddToRoadmapOut,
    AddToRoadmapRequest,
    AssessmentAttemptOut,
    AssessmentAutosaveRequest,
    AssessmentCreateRequest,
    AssessmentDefinitionOut,
    CodingAnalyticsOut,
    CodingHintOut,
    CodingProblemDetailOut,
    CodingReviewOut,
    CodingSubmissionOut,
    CodingTopicOut,
    DraftOut,
    GenerateProblemPayload,
    PlacementEvaluateOut,
    PlacementEvaluateRequest,
    PracticeTrackDetailOut,
    PracticeTrackOut,
    ProblemListOut,
    RequestHintPayload,
    RequestReviewPayload,
    RevealSolutionOut,
    RevealSolutionRequest,
    RunCodeRequest,
    RuntimeOut,
    SaveDraftRequest,
    SQLChallengeDetailOut,
    SQLChallengeSummaryOut,
    SQLExecuteOut,
    SQLExecuteRequest,
    SQLRevealOut,
    SubmitSolutionRequest,
    VerifyProblemOut,
    WorkerHealthOut,
)
from app.modules.coding.service import CodingService
from app.modules.coding.sql_engine import SQLPracticeService

router = APIRouter(prefix="/coding", tags=["coding"])


def get_execution_gateway(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CodeExecutionGateway:
    """Dependency-injectable CodeExecutionGateway scoped safely by settings."""
    return Judge0ExecutionGateway(settings)


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden in offline tests)."""
    return AIGateway(settings)


@router.get("/runtimes", response_model=list[RuntimeOut])
async def list_verified_coding_runtimes(
    _current_user: Annotated[User, Depends(get_current_user)],
    gateway: Annotated[CodeExecutionGateway, Depends(get_execution_gateway)],
) -> list[RuntimeOut]:
    specs = await gateway.list_runtimes()
    return [
        RuntimeOut(
            language=s.language,
            display_name=s.display_name,
            monaco_language=s.monaco_language,
            judge0_language_id=s.judge0_language_id,
            version_label=s.version_label,
            is_available=s.is_available,
            is_verified=s.is_verified,
            unavailable_reason=s.unavailable_reason,
        )
        for s in specs
    ]


@router.get("/worker-health", response_model=WorkerHealthOut)
async def get_execution_worker_health(
    _current_user: Annotated[User, Depends(get_current_user)],
    gateway: Annotated[CodeExecutionGateway, Depends(get_execution_gateway)],
) -> WorkerHealthOut:
    h = await gateway.get_health()
    return WorkerHealthOut(
        execution_enabled=h.execution_enabled,
        worker_configured=h.worker_configured,
        worker_reachable=h.worker_reachable,
        worker_provider=h.worker_provider,
        sandbox_isolation_mode=h.sandbox_isolation_mode,
        max_concurrent=h.max_concurrent,
        pending_jobs=h.pending_jobs,
        available_languages=h.available_languages,
        blocker_reason=h.blocker_reason,
    )


@router.get("/topics", response_model=list[CodingTopicOut])
async def list_coding_topics(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[CodingTopicOut]:
    return await CodingService(session, settings).list_topics(user_id=current_user.id)


@router.get("/problems", response_model=ProblemListOut)
async def list_coding_problems(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    topic: Annotated[str | None, Query()] = None,
    difficulty: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    source_type: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProblemListOut:
    return await CodingService(session, settings).list_problems(
        user_id=current_user.id,
        topic=topic,
        difficulty=difficulty,
        q=q,
        source_type=source_type,
        limit=limit,
        offset=offset,
    )


@router.get("/problems/{problem_id}", response_model=CodingProblemDetailOut)
async def get_coding_problem_detail(
    problem_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CodingProblemDetailOut:
    return await CodingService(session, settings).get_problem_detail(
        user_id=current_user.id, problem_id=problem_id
    )


@router.post("/problems/{problem_id}/reveal", response_model=RevealSolutionOut)
async def reveal_problem_reference_solution(
    problem_id: uuid.UUID,
    payload: RevealSolutionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> RevealSolutionOut:
    return await CodingService(session, settings).reveal_reference_solution(
        user_id=current_user.id, problem_id=problem_id, payload=payload
    )


@router.put("/problems/{problem_id}/draft", response_model=DraftOut)
async def save_coding_draft(
    problem_id: uuid.UUID,
    payload: SaveDraftRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DraftOut:
    return await CodingService(session, settings).save_draft(
        user_id=current_user.id, problem_id=problem_id, payload=payload
    )


@router.delete("/problems/{problem_id}/draft", status_code=status.HTTP_204_NO_CONTENT)
async def reset_coding_draft(
    problem_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    language: Annotated[str | None, Query()] = None,
) -> None:
    await CodingService(session, settings).reset_draft(
        user_id=current_user.id, problem_id=problem_id, language=language
    )


@router.post("/problems/{problem_id}/run", response_model=CodingSubmissionOut)
async def run_coding_problem(
    problem_id: uuid.UUID,
    payload: RunCodeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[CodeExecutionGateway, Depends(get_execution_gateway)],
) -> CodingSubmissionOut:
    return await CodingService(session, settings).run_code(
        user_id=current_user.id, problem_id=problem_id, payload=payload, gateway=gateway
    )


@router.post(
    "/problems/{problem_id}/submit",
    response_model=CodingSubmissionOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_coding_solution(
    problem_id: uuid.UUID,
    payload: SubmitSolutionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[CodeExecutionGateway, Depends(get_execution_gateway)],
) -> CodingSubmissionOut:
    return await CodingService(session, settings).submit_solution(
        user_id=current_user.id, problem_id=problem_id, payload=payload, gateway=gateway
    )


@router.get("/submissions", response_model=list[CodingSubmissionOut])
async def list_coding_submissions(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    problem_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[CodingSubmissionOut]:
    return await CodingService(session, settings).list_submissions(
        user_id=current_user.id, problem_id=problem_id
    )


@router.get("/submissions/{submission_id}", response_model=CodingSubmissionOut)
async def get_coding_submission(
    submission_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CodingSubmissionOut:
    return await CodingService(session, settings).get_submission(
        user_id=current_user.id, submission_id=submission_id
    )


@router.delete("/submissions/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_coding_submission(
    submission_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await CodingService(session, settings).delete_submission(
        user_id=current_user.id, submission_id=submission_id
    )


@router.get("/problems/{problem_id}/hints", response_model=list[CodingHintOut])
async def list_problem_hints(
    problem_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[CodingHintOut]:
    return await CodingMentorService(session, settings).list_hints(
        user_id=current_user.id, problem_id=problem_id
    )


@router.post("/problems/{problem_id}/hints", response_model=CodingHintOut)
async def request_problem_hint(
    problem_id: uuid.UUID,
    payload: RequestHintPayload,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> CodingHintOut:
    return await CodingMentorService(session, settings).request_hint(
        user_id=current_user.id,
        problem_id=problem_id,
        payload=payload,
        ai_gateway=ai_gateway,
    )


@router.get("/problems/{problem_id}/reviews", response_model=list[CodingReviewOut])
async def list_problem_reviews(
    problem_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[CodingReviewOut]:
    return await CodingMentorService(session, settings).list_reviews(
        user_id=current_user.id, problem_id=problem_id
    )


@router.post("/problems/{problem_id}/review", response_model=CodingReviewOut)
async def request_problem_review(
    problem_id: uuid.UUID,
    payload: RequestReviewPayload,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> CodingReviewOut:
    return await CodingMentorService(session, settings).request_review(
        user_id=current_user.id,
        problem_id=problem_id,
        payload=payload,
        ai_gateway=ai_gateway,
    )


@router.post(
    "/problems/generate",
    response_model=CodingProblemDetailOut,
    status_code=status.HTTP_201_CREATED,
)
async def generate_coding_problem(
    payload: GenerateProblemPayload,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> CodingProblemDetailOut:
    return await CodingMentorService(session, settings).generate_problem(
        user_id=current_user.id,
        payload=payload,
        ai_gateway=ai_gateway,
    )


@router.post("/problems/{problem_id}/verify", response_model=VerifyProblemOut)
async def verify_generated_problem(
    problem_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[CodeExecutionGateway, Depends(get_execution_gateway)],
) -> VerifyProblemOut:
    return await CodingMentorService(session, settings).verify_generated_problem(
        user_id=current_user.id,
        problem_id=problem_id,
        gateway=gateway,
    )


@router.get("/sql/challenges", response_model=list[SQLChallengeSummaryOut])
async def list_sql_challenges(
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    category: Annotated[str | None, Query()] = None,
) -> list[SQLChallengeSummaryOut]:
    return await SQLPracticeService(session, settings).list_challenges(category=category)


@router.get("/sql/challenges/{challenge_id}", response_model=SQLChallengeDetailOut)
async def get_sql_challenge(
    challenge_id: uuid.UUID,
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SQLChallengeDetailOut:
    return await SQLPracticeService(session, settings).get_challenge(challenge_id=challenge_id)


@router.post("/sql/challenges/{challenge_id}/execute", response_model=SQLExecuteOut)
async def execute_sql_challenge(
    challenge_id: uuid.UUID,
    payload: SQLExecuteRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SQLExecuteOut:
    return await SQLPracticeService(session, settings).execute_challenge(
        user_id=current_user.id, challenge_id=challenge_id, query_sql=payload.query_sql
    )


@router.post("/sql/challenges/{challenge_id}/reveal", response_model=SQLRevealOut)
async def reveal_sql_challenge_solution(
    challenge_id: uuid.UUID,
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    confirm_reveal: Annotated[bool, Query()] = True,
) -> SQLRevealOut:
    return await SQLPracticeService(session, settings).reveal_solution(
        challenge_id=challenge_id, confirm_reveal=confirm_reveal
    )


@router.get("/placement/tracks", response_model=list[PracticeTrackOut])
async def list_placement_tracks(
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PracticeTrackOut]:
    return await PlacementService(session).list_tracks()


@router.get("/placement/tracks/{track_slug}", response_model=PracticeTrackDetailOut)
async def get_placement_track_detail(
    track_slug: str,
    _current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PracticeTrackDetailOut:
    return await PlacementService(session).get_track_detail(track_slug=track_slug)


@router.post("/placement/tracks/{track_slug}/evaluate", response_model=PlacementEvaluateOut)
async def evaluate_placement_track(
    track_slug: str,
    payload: PlacementEvaluateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PlacementEvaluateOut:
    return await PlacementService(session).evaluate_track(
        user_id=current_user.id, track_slug=track_slug, payload=payload
    )


@router.get("/assessments", response_model=list[AssessmentDefinitionOut])
async def list_coding_assessments(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[AssessmentDefinitionOut]:
    return await AssessmentAnalyticsService(session, settings).list_assessments(
        user_id=current_user.id
    )


@router.post(
    "/assessments",
    response_model=AssessmentDefinitionOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_coding_assessment(
    payload: AssessmentCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AssessmentDefinitionOut:
    return await AssessmentAnalyticsService(session, settings).create_custom_assessment(
        user_id=current_user.id, payload=payload
    )


@router.post("/assessments/{assessment_id}/start", response_model=AssessmentAttemptOut)
async def start_coding_assessment(
    assessment_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AssessmentAttemptOut:
    return await AssessmentAnalyticsService(session, settings).start_assessment(
        user_id=current_user.id, assessment_id=assessment_id
    )


@router.get("/assessments/attempts", response_model=list[AssessmentAttemptOut])
async def list_coding_assessment_attempts(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[AssessmentAttemptOut]:
    return await AssessmentAnalyticsService(session, settings).list_attempts(
        user_id=current_user.id
    )


@router.get("/assessments/attempts/{attempt_id}", response_model=AssessmentAttemptOut)
async def get_coding_assessment_attempt(
    attempt_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AssessmentAttemptOut:
    return await AssessmentAnalyticsService(session, settings).get_attempt(
        user_id=current_user.id, attempt_id=attempt_id
    )


@router.put("/assessments/attempts/{attempt_id}/autosave", response_model=AssessmentAttemptOut)
async def autosave_coding_assessment_attempt(
    attempt_id: uuid.UUID,
    payload: AssessmentAutosaveRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AssessmentAttemptOut:
    return await AssessmentAnalyticsService(session, settings).autosave_attempt(
        user_id=current_user.id, attempt_id=attempt_id, payload=payload
    )


@router.post("/assessments/attempts/{attempt_id}/finalize", response_model=AssessmentAttemptOut)
async def finalize_coding_assessment_attempt(
    attempt_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AssessmentAttemptOut:
    return await AssessmentAnalyticsService(session, settings).finalize_attempt(
        user_id=current_user.id, attempt_id=attempt_id
    )


@router.get("/adaptive-recommendations", response_model=AdaptiveRecommendationsOut)
async def get_coding_adaptive_recommendations(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdaptiveRecommendationsOut:
    return await AssessmentAnalyticsService(session, settings).get_adaptive_recommendations(
        user_id=current_user.id
    )


@router.post("/adaptive-recommendations/add-to-roadmap", response_model=AddToRoadmapOut)
async def add_coding_recommendation_to_roadmap(
    payload: AddToRoadmapRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AddToRoadmapOut:
    return await AssessmentAnalyticsService(session, settings).add_recommendation_to_roadmap(
        user_id=current_user.id, payload=payload
    )


@router.get("/analytics", response_model=CodingAnalyticsOut)
async def get_coding_analytics(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CodingAnalyticsOut:
    return await AssessmentAnalyticsService(session, settings).get_coding_analytics(
        user_id=current_user.id
    )
