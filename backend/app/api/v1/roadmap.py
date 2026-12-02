"""Personalized Learning Roadmap API endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.roadmap.schemas import (
    AdaptationRecommendationOut,
    ApplyAdaptationRequest,
    LearningRoadmapDetailOut,
    LearningRoadmapSummaryOut,
    LearningTaskCreateRequest,
    LearningTaskOut,
    LearningTaskUpdateRequest,
    ProgressSummaryOut,
    RoadmapCreateRequest,
    RoadmapRegenerateRequest,
    RoadmapUpdateRequest,
)
from app.modules.roadmap.service import RoadmapService

router = APIRouter(prefix="/roadmaps", tags=["roadmaps"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden in offline tests)."""
    return AIGateway(settings)


@router.get("", response_model=list[LearningRoadmapSummaryOut])
async def list_roadmaps(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[LearningRoadmapSummaryOut]:
    rows = await RoadmapService(session, settings).list_roadmaps(user_id=current_user.id)
    return [LearningRoadmapSummaryOut.model_validate(r) for r in rows]


@router.post("", response_model=LearningRoadmapDetailOut, status_code=status.HTTP_201_CREATED)
async def create_roadmap(
    payload: RoadmapCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> LearningRoadmapDetailOut:
    rm = await RoadmapService(session, settings).create_roadmap(
        user_id=current_user.id, payload=payload, gateway=gateway
    )
    return LearningRoadmapDetailOut.model_validate(rm)


@router.get("/progress/summary", response_model=ProgressSummaryOut)
async def get_learning_progress_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProgressSummaryOut:
    """Aggregate self-paced study completion, logged minutes, and recent progress events."""
    return await RoadmapService(session, settings).get_progress_summary(user_id=current_user.id)


@router.get("/{roadmap_id}", response_model=LearningRoadmapDetailOut)
async def get_roadmap(
    roadmap_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> LearningRoadmapDetailOut:
    rm = await RoadmapService(session, settings).get_roadmap(
        user_id=current_user.id, roadmap_id=roadmap_id
    )
    return LearningRoadmapDetailOut.model_validate(rm)


@router.patch("/{roadmap_id}", response_model=LearningRoadmapDetailOut)
async def update_roadmap(
    roadmap_id: uuid.UUID,
    payload: RoadmapUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> LearningRoadmapDetailOut:
    rm = await RoadmapService(session, settings).update_roadmap(
        user_id=current_user.id, roadmap_id=roadmap_id, payload=payload
    )
    return LearningRoadmapDetailOut.model_validate(rm)


@router.post("/{roadmap_id}/regenerate", response_model=LearningRoadmapDetailOut)
async def regenerate_roadmap(
    roadmap_id: uuid.UUID,
    payload: RoadmapRegenerateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> LearningRoadmapDetailOut:
    rm = await RoadmapService(session, settings).regenerate_roadmap(
        user_id=current_user.id, roadmap_id=roadmap_id, payload=payload, gateway=gateway
    )
    return LearningRoadmapDetailOut.model_validate(rm)


@router.get("/{roadmap_id}/adaptation-check", response_model=AdaptationRecommendationOut)
async def check_roadmap_adaptation(
    roadmap_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdaptationRecommendationOut:
    """Evaluate overdue/challenging tasks and newer gap/GitHub signals for adaptation."""
    return await RoadmapService(session, settings).check_adaptation(
        user_id=current_user.id, roadmap_id=roadmap_id
    )


@router.post("/{roadmap_id}/adapt", response_model=LearningRoadmapDetailOut)
async def apply_roadmap_adaptation(
    roadmap_id: uuid.UUID,
    payload: ApplyAdaptationRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> LearningRoadmapDetailOut:
    """Apply user-approved schedule adaptation, preserving completed tasks cleanly."""
    rm = await RoadmapService(session, settings).apply_adaptation(
        user_id=current_user.id, roadmap_id=roadmap_id, payload=payload, gateway=gateway
    )
    return LearningRoadmapDetailOut.model_validate(rm)


@router.get("/{roadmap_id}/export")
async def export_roadmap_markdown(
    roadmap_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Download portable Markdown study plan checklist."""
    filename, md = await RoadmapService(session, settings).export_roadmap_markdown(
        user_id=current_user.id, roadmap_id=roadmap_id
    )
    return Response(
        content=md.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/{roadmap_id}/tasks", response_model=LearningTaskOut, status_code=status.HTTP_201_CREATED
)
async def add_roadmap_task(
    roadmap_id: uuid.UUID,
    payload: LearningTaskCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> LearningTaskOut:
    task = await RoadmapService(session, settings).add_task(
        user_id=current_user.id, roadmap_id=roadmap_id, payload=payload
    )
    return LearningTaskOut.model_validate(task)


@router.patch("/{roadmap_id}/tasks/{task_id}", response_model=LearningTaskOut)
async def update_roadmap_task(
    roadmap_id: uuid.UUID,
    task_id: uuid.UUID,
    payload: LearningTaskUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> LearningTaskOut:
    task = await RoadmapService(session, settings).update_task(
        user_id=current_user.id, roadmap_id=roadmap_id, task_id=task_id, payload=payload
    )
    return LearningTaskOut.model_validate(task)


@router.delete("/{roadmap_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_roadmap(
    roadmap_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await RoadmapService(session, settings).delete_roadmap(
        user_id=current_user.id, roadmap_id=roadmap_id
    )
