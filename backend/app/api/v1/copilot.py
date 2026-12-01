"""AI Application Copilot endpoints (cover letters, emails, outreach, versioning, export)."""

from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.applications.schemas import (
    CopilotDocumentOut,
    CopilotGenerateRequest,
    CopilotUpdateRequest,
)
from app.modules.applications.service import CopilotService
from app.modules.auth.models import User

router = APIRouter(prefix="/copilot", tags=["copilot"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway for offline mocking in tests."""
    return AIGateway(settings)


@router.get("/documents", response_model=list[CopilotDocumentOut])
async def list_copilot_documents(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    job_posting_id: Annotated[uuid.UUID | None, Query()] = None,
    application_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[CopilotDocumentOut]:
    docs = await CopilotService(session).list_documents(
        user_id=current_user.id,
        job_posting_id=job_posting_id,
        application_id=application_id,
    )
    return [CopilotDocumentOut.model_validate(d) for d in docs]


@router.post("/generate", response_model=CopilotDocumentOut, status_code=status.HTTP_201_CREATED)
async def generate_copilot_draft(
    payload: CopilotGenerateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> CopilotDocumentOut:
    doc = await CopilotService(session).generate_document(
        user_id=current_user.id,
        payload=payload,
        gateway=gateway,
    )
    return CopilotDocumentOut.model_validate(doc)


@router.get("/documents/{doc_id}", response_model=CopilotDocumentOut)
async def get_copilot_document(
    doc_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CopilotDocumentOut:
    doc = await CopilotService(session).get_document(user_id=current_user.id, doc_id=doc_id)
    return CopilotDocumentOut.model_validate(doc)


@router.get("/documents/{doc_id}/versions", response_model=list[CopilotDocumentOut])
async def list_copilot_versions(
    doc_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CopilotDocumentOut]:
    versions = await CopilotService(session).list_versions(user_id=current_user.id, doc_id=doc_id)
    return [CopilotDocumentOut.model_validate(v) for v in versions]


@router.patch("/documents/{doc_id}", response_model=CopilotDocumentOut)
async def update_copilot_document(
    doc_id: uuid.UUID,
    payload: CopilotUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CopilotDocumentOut:
    doc = await CopilotService(session).update_document(
        user_id=current_user.id, doc_id=doc_id, payload=payload
    )
    return CopilotDocumentOut.model_validate(doc)


@router.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_copilot_document(
    doc_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    await CopilotService(session).delete_document(user_id=current_user.id, doc_id=doc_id)


@router.post("/documents/{doc_id}/export")
async def export_copilot_document(
    doc_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    fmt: Annotated[Literal["pdf", "docx"], Query(alias="format")] = "pdf",
) -> Response:
    payload, media_type, filename = await CopilotService(session).export_document(
        user_id=current_user.id, doc_id=doc_id, fmt=fmt
    )
    return Response(
        content=payload,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )
