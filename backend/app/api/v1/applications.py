"""Smart Application Tracker API endpoints (Kanban stages, analytics, safe CSV export)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.applications.schemas import (
    ApplicationAnalyticsOut,
    ApplicationCreateRequest,
    ApplicationOut,
    ApplicationStatusChangeRequest,
    ApplicationUpdateRequest,
)
from app.modules.applications.service import ApplicationTrackerService
from app.modules.auth.models import User

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationOut])
async def list_applications(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    status_filter: Annotated[str, Query(alias="status")] = "",
    q: Annotated[str, Query()] = "",
) -> list[ApplicationOut]:
    return await ApplicationTrackerService(session).list_applications(
        user_id=current_user.id, status=status_filter, q=q
    )


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def create_application(
    payload: ApplicationCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApplicationOut:
    return await ApplicationTrackerService(session).create_application(
        user_id=current_user.id, payload=payload
    )


@router.get("/analytics", response_model=ApplicationAnalyticsOut)
async def get_application_analytics(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApplicationAnalyticsOut:
    return await ApplicationTrackerService(session).get_analytics(user_id=current_user.id)


@router.get("/export.csv")
async def export_applications_csv(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Response:
    payload = await ApplicationTrackerService(session).export_csv(user_id=current_user.id)
    return Response(
        content=payload,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="careerpilot_applications.csv"',
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )


@router.get("/{application_id}", response_model=ApplicationOut)
async def get_application(
    application_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApplicationOut:
    return await ApplicationTrackerService(session).get_application(
        user_id=current_user.id, application_id=application_id
    )


@router.patch("/{application_id}", response_model=ApplicationOut)
async def update_application(
    application_id: uuid.UUID,
    payload: ApplicationUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApplicationOut:
    return await ApplicationTrackerService(session).update_application(
        user_id=current_user.id, application_id=application_id, payload=payload
    )


@router.patch("/{application_id}/status", response_model=ApplicationOut)
async def change_application_status(
    application_id: uuid.UUID,
    payload: ApplicationStatusChangeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApplicationOut:
    return await ApplicationTrackerService(session).change_status(
        user_id=current_user.id, application_id=application_id, payload=payload
    )


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application(
    application_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    await ApplicationTrackerService(session).delete_application(
        user_id=current_user.id, application_id=application_id
    )
