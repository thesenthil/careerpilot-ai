"""Phase 6 AI Interview Preparation & Voice Interviewer API endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Query,
    Response,
    UploadFile,
    WebSocket,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.speech.gateway import build_speech_status
from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.exceptions import NotFoundError
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository
from app.modules.interviews.analytics_integrations import (
    add_interview_coaching_to_roadmap,
    build_interview_analytics,
    build_post_interview_coaching,
    update_session_confidence,
)
from app.modules.interviews.catalog.seeder import ensure_interview_catalog_seeded
from app.modules.interviews.company_packs import (
    SYSTEM_DESIGN_SCENARIOS,
    ensure_company_packs_seeded,
    evaluate_star_response,
    evaluate_system_design_submission,
)
from app.modules.interviews.context_builder import InterviewContextBuilder
from app.modules.interviews.engine import (
    InterviewEngine,
    serialize_session,
    serialize_session_summary,
)
from app.modules.interviews.evaluation_memory import (
    InterviewMemoryService,
    build_session_replay,
    edit_turn_transcript_and_recompute,
    format_replay_markdown,
)
from app.modules.interviews.models import AudioArtifact, CompanyPrepPack, InterviewQuestion
from app.modules.interviews.repository import (
    InterviewCatalogRepository,
    InterviewSessionRepository,
)
from app.modules.interviews.schemas import (
    AddInterviewCoachingToRoadmapOut,
    AddInterviewCoachingToRoadmapRequest,
    AudioArtifactOut,
    AudioPurgeOut,
    CategoryOut,
    CompanyPackOut,
    ContextPreviewRequest,
    CustomQuestionCreateRequest,
    GroundedContextOut,
    InterviewAnalyticsOut,
    InterviewMemoryOut,
    InterviewMemoryUpdateRequest,
    InterviewReplayOut,
    InterviewSessionOut,
    InterviewSessionSummaryOut,
    InterviewTurnOut,
    MemoryPurgeOut,
    PersonaOut,
    PostInterviewCoachingOut,
    QuestionDetailOut,
    QuestionListOut,
    QuestionSummaryOut,
    RubricOut,
    SessionConfidenceOut,
    SessionConfidenceRequest,
    SessionCreateRequest,
    SessionTurnSubmitRequest,
    SpeechMetricOut,
    StarCoachOut,
    StarCoachRequest,
    SystemDesignCheckOut,
    SystemDesignCheckRequest,
    SystemDesignScenarioOut,
    TurnBookmarkRequest,
    TurnStepResultOut,
    TurnTranscriptUpdateRequest,
    VoiceCapabilityStatusOut,
)
from app.modules.interviews.voice_manager import (
    VoiceSessionManager,
    delete_audio_artifact,
    purge_all_user_audio,
    store_opt_in_audio_artifact,
)

router = APIRouter(prefix="/interviews", tags=["interviews"])
_voice_ws_manager = VoiceSessionManager()


def get_interview_ai_gateway(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AIGateway:
    """Overridable AIGateway dependency for clean unit & integration testing."""
    return AIGateway(settings)


def _to_question_summary(row: InterviewQuestion) -> QuestionSummaryOut:
    return QuestionSummaryOut(
        id=row.id,
        slug=row.slug,
        category_slug=row.category_slug,
        topic=row.topic,
        question_type=row.question_type,
        difficulty=row.difficulty,
        experience_level=row.experience_level,
        relevant_roles=list(row.relevant_roles_json or []),
        prompt_md=row.prompt_md,
        source_label=row.source_label,
        is_assessment_only=row.is_assessment_only,
        version_number=row.version_number,
    )


def _to_question_detail(row: InterviewQuestion, *, hide_rubric_keys: bool) -> QuestionDetailOut:
    redacted = bool(hide_rubric_keys or row.is_assessment_only)
    if redacted:
        rubrics_out = [
            RubricOut(
                id=rub.id,
                category_slug=rub.category_slug,
                dimensions=list(rub.dimensions_json or []),
                hidden_answer_key_notes=None,
                is_hidden_during_assessment=True,
            )
            for rub in row.rubrics
        ]
        return QuestionDetailOut(
            id=row.id,
            slug=row.slug,
            category_slug=row.category_slug,
            topic=row.topic,
            question_type=row.question_type,
            difficulty=row.difficulty,
            experience_level=row.experience_level,
            relevant_roles=list(row.relevant_roles_json or []),
            prompt_md=row.prompt_md,
            follow_up_prompts=list(row.follow_up_prompts_json or []),
            expected_concepts=[],
            common_mistakes=[],
            educational_explanation="",
            example_answer="",
            rubrics=rubrics_out,
            rubrics_redacted=True,
            source_label=row.source_label,
            is_assessment_only=row.is_assessment_only,
            version_number=row.version_number,
            created_at=row.created_at,
        )

    rubrics_out = [
        RubricOut(
            id=rub.id,
            category_slug=rub.category_slug,
            dimensions=list(rub.dimensions_json or []),
            hidden_answer_key_notes=rub.hidden_answer_key_notes,
            is_hidden_during_assessment=rub.is_hidden_during_assessment,
        )
        for rub in row.rubrics
    ]
    return QuestionDetailOut(
        id=row.id,
        slug=row.slug,
        category_slug=row.category_slug,
        topic=row.topic,
        question_type=row.question_type,
        difficulty=row.difficulty,
        experience_level=row.experience_level,
        relevant_roles=list(row.relevant_roles_json or []),
        prompt_md=row.prompt_md,
        follow_up_prompts=list(row.follow_up_prompts_json or []),
        expected_concepts=list(row.expected_concepts_json or []),
        common_mistakes=list(row.common_mistakes_json or []),
        educational_explanation=row.educational_explanation,
        example_answer=row.example_answer,
        rubrics=rubrics_out,
        rubrics_redacted=False,
        source_label=row.source_label,
        is_assessment_only=row.is_assessment_only,
        version_number=row.version_number,
        created_at=row.created_at,
    )


@router.get("/categories", response_model=list[CategoryOut])
async def list_interview_categories(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CategoryOut]:
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    rows = await InterviewCatalogRepository(session).list_categories_with_counts(
        user_id=current_user.id
    )
    return [
        CategoryOut(
            id=cat.id,
            slug=cat.slug,
            name=cat.name,
            group_name=cat.group_name,
            sort_order=cat.sort_order,
            description=cat.description,
            question_count=cnt,
        )
        for cat, cnt in rows
    ]


@router.get("/personas", response_model=list[PersonaOut])
async def list_interviewer_personas(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PersonaOut]:
    _ = current_user
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    rows = await InterviewCatalogRepository(session).list_personas()
    return [PersonaOut.model_validate(row) for row in rows]


@router.get("/questions", response_model=QuestionListOut)
async def list_interview_questions(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    category: Annotated[str | None, Query()] = None,
    difficulty: Annotated[str | None, Query()] = None,
    experience_level: Annotated[str | None, Query()] = None,
    question_type: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> QuestionListOut:
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    items, total = await InterviewCatalogRepository(session).list_questions(
        user_id=current_user.id,
        category=category,
        difficulty=difficulty,
        experience_level=experience_level,
        question_type=question_type,
        q=q,
        limit=limit,
        offset=offset,
    )
    return QuestionListOut(
        items=[_to_question_summary(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/questions/{question_id}", response_model=QuestionDetailOut)
async def get_interview_question_detail(
    question_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    hide_rubric_keys: Annotated[bool, Query()] = False,
) -> QuestionDetailOut:
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    row = await InterviewCatalogRepository(session).get_question_for_user(
        question_id=question_id, user_id=current_user.id
    )
    if row is None:
        raise NotFoundError("Interview question not found.")
    return _to_question_detail(row, hide_rubric_keys=hide_rubric_keys)


@router.post("/questions", response_model=QuestionDetailOut, status_code=status.HTTP_201_CREATED)
async def create_custom_interview_question(
    payload: CustomQuestionCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> QuestionDetailOut:
    await ensure_interview_catalog_seeded(session)
    row = await InterviewCatalogRepository(session).create_custom_question(
        user_id=current_user.id,
        category_slug=payload.category_slug,
        topic=payload.topic,
        question_type=payload.question_type,
        difficulty=payload.difficulty,
        experience_level=payload.experience_level,
        prompt_md=payload.prompt_md,
        expected_concepts=payload.expected_concepts,
        common_mistakes=payload.common_mistakes,
        follow_up_prompts=payload.follow_up_prompts,
        educational_explanation=payload.educational_explanation,
        example_answer=payload.example_answer,
        is_assessment_only=payload.is_assessment_only,
    )
    await session.commit()
    return _to_question_detail(row, hide_rubric_keys=False)


# --- Phase 6B: Grounded Context Preview & Adaptive Interview Sessions ---


@router.post("/context-preview", response_model=GroundedContextOut)
async def preview_interview_context(
    payload: ContextPreviewRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> GroundedContextOut:
    return await InterviewContextBuilder(session).build_context(
        user_id=current_user.id,
        profile_id=payload.profile_id,
        resume_id=payload.resume_id,
        job_posting_id=payload.job_posting_id,
        application_id=payload.application_id,
        company_pack_slug=payload.company_pack_slug,
        include_github=payload.include_github,
        include_skill_gaps=payload.include_skill_gaps,
        use_interview_memory=payload.use_interview_memory,
    )


@router.get("/sessions", response_model=list[InterviewSessionSummaryOut])
async def list_interview_sessions(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[InterviewSessionSummaryOut]:
    rows = await InterviewSessionRepository(session).list_sessions(
        user_id=current_user.id, limit=limit, offset=offset
    )
    return [serialize_session_summary(row) for row in rows]


@router.post("/sessions", response_model=InterviewSessionOut, status_code=status.HTTP_201_CREATED)
async def create_interview_session(
    payload: SessionCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_interview_ai_gateway)],
) -> InterviewSessionOut:
    await ensure_interview_catalog_seeded(session)
    engine = InterviewEngine(session, settings, ai_gateway)
    out = await engine.create_session(user_id=current_user.id, payload=payload)
    await session.commit()
    return out


@router.get("/sessions/{session_id}", response_model=InterviewSessionOut)
async def get_interview_session(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> InterviewSessionOut:
    row = await InterviewSessionRepository(session).get_session(
        user_id=current_user.id, session_id=session_id
    )
    if row is None:
        raise NotFoundError("Interview session not found.")
    return serialize_session(row)


@router.post("/sessions/{session_id}/start", response_model=InterviewSessionOut)
async def start_interview_session(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_interview_ai_gateway)],
) -> InterviewSessionOut:
    await ensure_interview_catalog_seeded(session)
    out = await InterviewEngine(session, settings, ai_gateway).start_session(
        user_id=current_user.id, session_id=session_id
    )
    await session.commit()
    return out


@router.post("/sessions/{session_id}/pause", response_model=InterviewSessionOut)
async def pause_interview_session(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    elapsed_seconds: Annotated[int | None, Query(ge=0)] = None,
) -> InterviewSessionOut:
    out = await InterviewEngine(session, settings).pause_session(
        user_id=current_user.id, session_id=session_id, elapsed_seconds=elapsed_seconds
    )
    await session.commit()
    return out


@router.post("/sessions/{session_id}/resume", response_model=InterviewSessionOut)
async def resume_interview_session(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_interview_ai_gateway)],
) -> InterviewSessionOut:
    await ensure_interview_catalog_seeded(session)
    out = await InterviewEngine(session, settings, ai_gateway).resume_session(
        user_id=current_user.id, session_id=session_id
    )
    await session.commit()
    return out


@router.post("/sessions/{session_id}/cancel", response_model=InterviewSessionOut)
async def cancel_interview_session(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> InterviewSessionOut:
    out = await InterviewEngine(session, settings).cancel_session(
        user_id=current_user.id, session_id=session_id
    )
    await session.commit()
    return out


@router.post("/sessions/{session_id}/turns", response_model=TurnStepResultOut)
async def submit_interview_turn(
    session_id: uuid.UUID,
    payload: SessionTurnSubmitRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_interview_ai_gateway)],
) -> TurnStepResultOut:
    await ensure_interview_catalog_seeded(session)
    out = await InterviewEngine(session, settings, ai_gateway).submit_turn(
        user_id=current_user.id, session_id=session_id, payload=payload
    )
    await session.commit()
    return out


@router.patch("/sessions/{session_id}/turns/{turn_id}/bookmark", response_model=InterviewTurnOut)
async def bookmark_interview_turn(
    session_id: uuid.UUID,
    turn_id: uuid.UUID,
    payload: TurnBookmarkRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> InterviewTurnOut:
    out = await InterviewEngine(session, settings).bookmark_turn(
        user_id=current_user.id,
        session_id=session_id,
        turn_id=turn_id,
        is_bookmarked=payload.is_bookmarked,
        bookmark_note=payload.bookmark_note,
    )
    await session.commit()
    return out


# --- Phase 6C: Modular Voice Gateways, Authenticated WebSockets & Opt-In Audio ---


@router.get("/voice/status", response_model=VoiceCapabilityStatusOut)
async def get_voice_capability_status(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> VoiceCapabilityStatusOut:
    st = build_speech_status(settings)
    consents = {
        c.consent_type: c.granted
        for c in await AuthRepository(session).list_consents(current_user.id)
    }
    return VoiceCapabilityStatusOut(
        stt_provider=st.stt_provider,
        tts_provider=st.tts_provider,
        gemini_live_enabled=st.gemini_live_enabled,
        gemini_live_reason=st.gemini_live_reason,
        local_stt_installed=st.local_stt_installed,
        local_stt_reason=st.local_stt_reason,
        browser_web_speech_client_supported=st.browser_web_speech_client_supported,
        supported_languages=list(st.supported_languages),
        vendor_cloud_disclosure=st.vendor_cloud_disclosure,
        max_audio_upload_bytes=st.max_audio_upload_bytes,
        audio_retention_days=st.audio_retention_days,
        user_consents=consents,
    )


@router.websocket("/ws/{session_id}")
async def interview_voice_websocket(
    websocket: WebSocket,
    session_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_interview_ai_gateway)],
) -> None:
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    await _voice_ws_manager.handle_connection(
        websocket=websocket,
        session_id=session_id,
        db=session,
        settings=settings,
        ai_gateway=ai_gateway,
    )


@router.post(
    "/sessions/{session_id}/audio",
    response_model=AudioArtifactOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_session_audio_clip(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: Annotated[UploadFile, File(...)],
    turn_id: Annotated[uuid.UUID | None, Form()] = None,
    duration_seconds: Annotated[float | None, Form()] = None,
) -> AudioArtifactOut:
    artifact = await store_opt_in_audio_artifact(
        db=session,
        settings=settings,
        user_id=current_user.id,
        session_id=session_id,
        file=file,
        turn_id=turn_id,
        duration_seconds=duration_seconds,
    )
    await session.commit()
    return AudioArtifactOut.model_validate(artifact)


@router.get("/sessions/{session_id}/audio", response_model=list[AudioArtifactOut])
async def list_session_audio_clips(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AudioArtifactOut]:
    sess_row = await InterviewSessionRepository(session).get_session(
        user_id=current_user.id, session_id=session_id
    )
    if sess_row is None:
        raise NotFoundError("Interview session not found.")
    rows = list(
        (
            await session.scalars(
                select(AudioArtifact)
                .where(
                    AudioArtifact.session_id == session_id,
                    AudioArtifact.user_id == current_user.id,
                    AudioArtifact.deleted_at.is_(None),
                )
                .order_by(AudioArtifact.created_at.asc())
            )
        ).all()
    )
    return [AudioArtifactOut.model_validate(r) for r in rows]


@router.delete("/sessions/{session_id}/audio/{artifact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session_audio_clip(
    session_id: uuid.UUID,
    artifact_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await delete_audio_artifact(
        db=session,
        settings=settings,
        user_id=current_user.id,
        session_id=session_id,
        artifact_id=artifact_id,
    )
    await session.commit()


@router.delete("/audio", response_model=AudioPurgeOut)
async def purge_all_my_audio_clips(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AudioPurgeOut:
    cnt = await purge_all_user_audio(db=session, settings=settings, user_id=current_user.id)
    await session.commit()
    return AudioPurgeOut(deleted_count=cnt)


# --- Phase 6D: 13 Company Prep Packs, STAR Coach & System Design Studio ---


def _to_company_pack_out(pack: CompanyPrepPack) -> CompanyPackOut:
    return CompanyPackOut(
        id=pack.id,
        slug=pack.slug,
        company_name=pack.company_name,
        company_type=pack.company_type,
        topics=list(pack.topics_json or []),
        format_guidance_md=pack.format_guidance_md,
        dsa_topics=list(pack.dsa_topics_json or []),
        fundamentals=list(pack.fundamentals_json or []),
        hr_themes=list(pack.hr_themes_json or []),
        behavioral_themes=list(pack.behavioral_themes_json or []),
        checklist=list(pack.checklist_json or []),
        source_urls=list(pack.source_urls_json or []),
        verified_date=pack.verified_date,
        disclaimer=pack.disclaimer,
    )


@router.get("/company-packs", response_model=list[CompanyPackOut])
async def list_company_prep_packs(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    company_type: Annotated[str | None, Query()] = None,
) -> list[CompanyPackOut]:
    _ = current_user
    await ensure_company_packs_seeded(session)
    await session.commit()
    stmt = select(CompanyPrepPack).order_by(CompanyPrepPack.slug.asc())
    if company_type and company_type.strip():
        stmt = stmt.where(CompanyPrepPack.company_type == company_type.strip().lower())
    rows = list((await session.scalars(stmt)).all())
    return [_to_company_pack_out(r) for r in rows]


@router.get("/company-packs/{slug}", response_model=CompanyPackOut)
async def get_company_prep_pack(
    slug: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CompanyPackOut:
    _ = current_user
    await ensure_company_packs_seeded(session)
    await session.commit()
    row = await session.scalar(
        select(CompanyPrepPack).where(CompanyPrepPack.slug == slug.strip().lower())
    )
    if row is None:
        raise NotFoundError("Company prep pack not found.")
    return _to_company_pack_out(row)


@router.post("/star-coach", response_model=StarCoachOut)
async def evaluate_star_coach_story(
    payload: StarCoachRequest,
    current_user: Annotated[User, Depends(get_current_user)],
) -> StarCoachOut:
    _ = current_user
    return evaluate_star_response(
        prompt=payload.prompt,
        situation=payload.situation,
        task=payload.task,
        action=payload.action,
        result=payload.result,
    )


@router.get("/system-design/scenarios", response_model=list[SystemDesignScenarioOut])
async def list_system_design_scenarios(
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[SystemDesignScenarioOut]:
    _ = current_user
    return list(SYSTEM_DESIGN_SCENARIOS)


@router.post("/system-design/evaluate", response_model=SystemDesignCheckOut)
async def check_system_design_notes(
    payload: SystemDesignCheckRequest,
    current_user: Annotated[User, Depends(get_current_user)],
) -> SystemDesignCheckOut:
    _ = current_user
    return evaluate_system_design_submission(
        scenario_slug=payload.scenario_slug,
        components=payload.components,
        connections=payload.connections,
        requirements_notes=payload.requirements_notes,
        capacity_notes=payload.capacity_notes,
        data_model_notes=payload.data_model_notes,
        tradeoffs_notes=payload.tradeoffs_notes,
    )


# --- Phase 6E: Transcript Correction, Speech Analytics, Replay & Memory ---


@router.patch(
    "/sessions/{session_id}/turns/{turn_id}/transcript",
    response_model=SpeechMetricOut,
)
async def correct_turn_transcript(
    session_id: uuid.UUID,
    turn_id: uuid.UUID,
    payload: TurnTranscriptUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    ai_gateway: Annotated[AIGateway, Depends(get_interview_ai_gateway)],
) -> SpeechMetricOut:
    out = await edit_turn_transcript_and_recompute(
        db=session,
        settings=settings,
        ai_gateway=ai_gateway,
        user_id=current_user.id,
        session_id=session_id,
        turn_id=turn_id,
        payload=payload,
    )
    await session.commit()
    return out


@router.get("/sessions/{session_id}/replay", response_model=InterviewReplayOut)
async def get_interview_session_replay(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> InterviewReplayOut:
    return await build_session_replay(db=session, user_id=current_user.id, session_id=session_id)


@router.get("/sessions/{session_id}/replay/export")
async def export_interview_session_replay(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Response:
    replay = await build_session_replay(db=session, user_id=current_user.id, session_id=session_id)
    md = format_replay_markdown(replay)
    return Response(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="interview-replay-{session_id}.md"'},
    )


@router.post("/sessions/{session_id}/memories/capture", response_model=list[InterviewMemoryOut])
async def capture_interview_memories(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[InterviewMemoryOut]:
    out = await InterviewMemoryService(session, settings).capture_from_session(
        user_id=current_user.id, session_id=session_id
    )
    await session.commit()
    return out


@router.get("/memories", response_model=list[InterviewMemoryOut])
async def list_interview_memories(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[InterviewMemoryOut]:
    return await InterviewMemoryService(session, settings).list_memories(
        user_id=current_user.id, query_text=q, limit=limit
    )


@router.patch("/memories/{memory_id}", response_model=InterviewMemoryOut)
async def update_interview_memory(
    memory_id: uuid.UUID,
    payload: InterviewMemoryUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> InterviewMemoryOut:
    out = await InterviewMemoryService(session, settings).update_memory(
        user_id=current_user.id, memory_id=memory_id, payload=payload
    )
    await session.commit()
    return out


@router.delete("/memories/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_interview_memory(
    memory_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await InterviewMemoryService(session, settings).delete_memory(
        user_id=current_user.id, memory_id=memory_id
    )
    await session.commit()


@router.delete("/memories", response_model=MemoryPurgeOut)
async def purge_all_interview_memories(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> MemoryPurgeOut:
    cnt = await InterviewMemoryService(session, settings).purge_all_memories(
        user_id=current_user.id
    )
    await session.commit()
    return MemoryPurgeOut(deleted_count=cnt)


# --- Phase 6F: Readiness Analytics, Confidence & Cross-Module Coaching ---


@router.get("/analytics", response_model=InterviewAnalyticsOut)
async def get_interview_analytics(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> InterviewAnalyticsOut:
    await ensure_interview_catalog_seeded(session)
    out = await build_interview_analytics(db=session, user_id=current_user.id)
    await session.commit()
    return out


@router.post("/sessions/{session_id}/confidence", response_model=SessionConfidenceOut)
async def set_session_self_confidence(
    session_id: uuid.UUID,
    payload: SessionConfidenceRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SessionConfidenceOut:
    out = await update_session_confidence(
        db=session,
        user_id=current_user.id,
        session_id=session_id,
        confidence=payload.confidence,
    )
    await session.commit()
    return out


@router.get("/sessions/{session_id}/coaching", response_model=PostInterviewCoachingOut)
async def get_post_interview_coaching(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PostInterviewCoachingOut:
    out = await build_post_interview_coaching(
        db=session,
        settings=settings,
        user_id=current_user.id,
        session_id=session_id,
    )
    await session.commit()
    return out


@router.post(
    "/sessions/{session_id}/add-to-roadmap",
    response_model=AddInterviewCoachingToRoadmapOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_session_coaching_to_roadmap(
    session_id: uuid.UUID,
    payload: AddInterviewCoachingToRoadmapRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AddInterviewCoachingToRoadmapOut:
    out = await add_interview_coaching_to_roadmap(
        db=session,
        settings=settings,
        user_id=current_user.id,
        session_id=session_id,
        payload=payload,
    )
    await session.commit()
    return out
