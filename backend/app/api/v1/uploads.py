"""Resume upload, parsing, draft editing, and secure deletion endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.resume.schemas import (
    ApplyDraftToProfileRequest,
    UpdateParsedDraftRequest,
    UploadedResumeDetailOut,
    UploadedResumeOut,
)
from app.modules.resume.service import ResumeUploadService

router = APIRouter(prefix="/uploads", tags=["resume-uploads"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden in offline/guardrail tests)."""
    return AIGateway(settings)


@router.get("", response_model=list[UploadedResumeOut])
async def list_uploads(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[UploadedResumeOut]:
    """List uploaded resume history for the current user."""
    items = await ResumeUploadService(session, settings).list_uploads(current_user.id)
    return [UploadedResumeOut.model_validate(item) for item in items]


@router.post("", response_model=UploadedResumeDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> UploadedResumeDetailOut:
    """Upload a PDF/DOCX resume, extract text, and parse into an editable draft."""
    raw_bytes = await file.read(settings.max_resume_upload_bytes + 1)
    created = await ResumeUploadService(session, settings).upload_and_parse(
        user_id=current_user.id,
        filename=file.filename or "resume.pdf",
        raw_bytes=raw_bytes,
    )
    return UploadedResumeDetailOut.model_validate(created)


@router.get("/{upload_id}", response_model=UploadedResumeDetailOut)
async def get_upload(
    upload_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> UploadedResumeDetailOut:
    """Fetch parsed draft and extracted text for an owned uploaded resume."""
    item = await ResumeUploadService(session, settings).get_upload(
        user_id=current_user.id, upload_id=upload_id
    )
    return UploadedResumeDetailOut.model_validate(item)


@router.patch("/{upload_id}", response_model=UploadedResumeDetailOut)
async def update_parsed_draft(
    upload_id: uuid.UUID,
    payload: UpdateParsedDraftRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> UploadedResumeDetailOut:
    """Save user edits to the parsed resume draft."""
    item = await ResumeUploadService(session, settings).update_draft(
        user_id=current_user.id, upload_id=upload_id, payload=payload
    )
    return UploadedResumeDetailOut.model_validate(item)


@router.post("/{upload_id}/ai-parse", response_model=UploadedResumeDetailOut)
async def ai_parse_upload(
    upload_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> UploadedResumeDetailOut:
    """Enhance parsed resume fields via AIGateway (requires ai_processing consent)."""
    item = await ResumeUploadService(session, settings).ai_assist_parse(
        user_id=current_user.id,
        upload_id=upload_id,
        gateway=gateway,
    )
    return UploadedResumeDetailOut.model_validate(item)


@router.post("/{upload_id}/apply-to-profile")
async def apply_draft_to_profile(
    upload_id: uuid.UUID,
    payload: ApplyDraftToProfileRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, int]:
    """Import user-reviewed parsed sections into an owned Master Profile."""
    return await ResumeUploadService(session, settings).apply_draft_to_profile(
        user_id=current_user.id, upload_id=upload_id, payload=payload
    )


@router.delete("/{upload_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_upload(
    upload_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    """Permanently delete uploaded binary file and metadata."""
    await ResumeUploadService(session, settings).delete_upload(
        user_id=current_user.id, upload_id=upload_id
    )
