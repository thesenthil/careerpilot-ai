"""AI Resume Builder, templates, versioning, and grounded AI writing endpoints."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.ai.schemas import (
    AIGenerationResult,
    BulletImprovementBatchAI,
    ResumeSummarySuggestionAI,
    ResumeTailorSuggestionAI,
)
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.resume.schemas import (
    AIBulletImproveRequest,
    AISummaryRequest,
    AITailorResumeRequest,
    ExportParityOut,
    ResumeCreateRequest,
    ResumeDetailOut,
    ResumeSummaryOut,
    ResumeUpdateRequest,
    ResumeVersionCreateRequest,
    ResumeVersionOut,
)
from app.modules.resume.service import ResumeBuilderService

router = APIRouter(prefix="/resumes", tags=["resumes"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden with FakeLLMProvider in tests)."""
    return AIGateway(settings)


@router.get("", response_model=list[ResumeSummaryOut])
async def list_resumes(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ResumeSummaryOut]:
    items = await ResumeBuilderService(session).list_resumes(current_user.id)
    return [ResumeSummaryOut.model_validate(r) for r in items]


@router.post("", response_model=ResumeDetailOut, status_code=status.HTTP_201_CREATED)
async def create_resume(
    payload: ResumeCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeDetailOut:
    created = await ResumeBuilderService(session).create_resume(
        user_id=current_user.id, payload=payload
    )
    return ResumeDetailOut.model_validate(created)


@router.get("/{resume_id}", response_model=ResumeDetailOut)
async def get_resume(
    resume_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeDetailOut:
    resume = await ResumeBuilderService(session).get_resume(
        user_id=current_user.id, resume_id=resume_id
    )
    return ResumeDetailOut.model_validate(resume)


@router.patch("/{resume_id}", response_model=ResumeDetailOut)
async def update_resume(
    resume_id: uuid.UUID,
    payload: ResumeUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeDetailOut:
    updated = await ResumeBuilderService(session).update_resume(
        user_id=current_user.id, resume_id=resume_id, payload=payload
    )
    return ResumeDetailOut.model_validate(updated)


@router.post("/{resume_id}/duplicate", response_model=ResumeDetailOut, status_code=201)
async def duplicate_resume(
    resume_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeDetailOut:
    copy = await ResumeBuilderService(session).duplicate_resume(
        user_id=current_user.id, resume_id=resume_id
    )
    return ResumeDetailOut.model_validate(copy)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    await ResumeBuilderService(session).delete_resume(user_id=current_user.id, resume_id=resume_id)


@router.get("/{resume_id}/versions", response_model=list[ResumeVersionOut])
async def list_versions(
    resume_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ResumeVersionOut]:
    versions = await ResumeBuilderService(session).list_versions(
        user_id=current_user.id, resume_id=resume_id
    )
    return [ResumeVersionOut.model_validate(v) for v in versions]


@router.post("/{resume_id}/versions", response_model=ResumeVersionOut, status_code=201)
async def create_version(
    resume_id: uuid.UUID,
    payload: ResumeVersionCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeVersionOut:
    ver = await ResumeBuilderService(session).create_version(
        user_id=current_user.id, resume_id=resume_id, change_note=payload.change_note
    )
    return ResumeVersionOut.model_validate(ver)


@router.post("/{resume_id}/versions/{version_id}/restore", response_model=ResumeDetailOut)
async def restore_version(
    resume_id: uuid.UUID,
    version_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeDetailOut:
    restored = await ResumeBuilderService(session).restore_version(
        user_id=current_user.id, resume_id=resume_id, version_id=version_id
    )
    return ResumeDetailOut.model_validate(restored)


@router.post(
    "/{resume_id}/ai/summary",
    response_model=AIGenerationResult[ResumeSummarySuggestionAI],
)
async def ai_generate_summary(
    resume_id: uuid.UUID,
    payload: AISummaryRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> AIGenerationResult[ResumeSummarySuggestionAI]:
    return await ResumeBuilderService(session).generate_summary(
        user_id=current_user.id, resume_id=resume_id, payload=payload, gateway=gateway
    )


@router.post(
    "/{resume_id}/ai/improve-bullets",
    response_model=AIGenerationResult[BulletImprovementBatchAI],
)
async def ai_improve_bullets(
    resume_id: uuid.UUID,
    payload: AIBulletImproveRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> AIGenerationResult[BulletImprovementBatchAI]:
    return await ResumeBuilderService(session).improve_bullets(
        user_id=current_user.id, resume_id=resume_id, payload=payload, gateway=gateway
    )


@router.post(
    "/{resume_id}/ai/tailor",
    response_model=AIGenerationResult[ResumeTailorSuggestionAI],
)
async def ai_tailor_resume(
    resume_id: uuid.UUID,
    payload: AITailorResumeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> AIGenerationResult[ResumeTailorSuggestionAI]:
    return await ResumeBuilderService(session).tailor_for_job(
        user_id=current_user.id, resume_id=resume_id, payload=payload, gateway=gateway
    )


@router.post("/{resume_id}/export")
async def export_resume(
    resume_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    format: Literal["pdf", "docx"] = Query(default="pdf"),
) -> Response:
    content_bytes, media_type, filename, parity = await ResumeBuilderService(
        session
    ).export_resume(
        user_id=current_user.id,
        resume_id=resume_id,
        fmt=format,
    )
    return Response(
        content=content_bytes,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "x-export-parity-score": str(parity.token_parity_ratio),
            "x-export-parity-passed": "true" if parity.passed else "false",
            "x-export-pdf-pages": str(parity.pdf_pages),
        },
    )


@router.get("/{resume_id}/export-checks", response_model=ExportParityOut)
async def get_export_parity_checks(
    resume_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ExportParityOut:
    return await ResumeBuilderService(session).check_export_parity(
        user_id=current_user.id, resume_id=resume_id
    )
