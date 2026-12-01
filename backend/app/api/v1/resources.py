"""Curated Free Learning Resources & AI Project Recommendations API routes."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.roadmap.resources_projects_service import (
    ProjectRecommendationService,
    ResourceLibraryService,
)
from app.modules.roadmap.schemas import (
    AddProjectToRoadmapRequest,
    LearningResourceOut,
    ProjectGenerateRequest,
    ProjectRecommendationOut,
    ResourceBookmarkUpdateRequest,
)

resources_router = APIRouter(prefix="/resources", tags=["resources"])
projects_router = APIRouter(prefix="/projects", tags=["projects"])


def get_ai_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> AIGateway:
    """Dependency-injectable AIGateway (overridden in offline tests)."""
    return AIGateway(settings)


class ValidateURLRequest(BaseModel):
    url: str = Field(min_length=8, max_length=500)


@resources_router.get("", response_model=list[LearningResourceOut])
async def list_learning_resources(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    q: Annotated[str, Query()] = "",
    skill: Annotated[str, Query()] = "",
    access_model: Annotated[str, Query()] = "",
    difficulty: Annotated[str, Query()] = "",
    bookmarked_only: Annotated[bool, Query()] = False,
) -> list[LearningResourceOut]:
    return await ResourceLibraryService(session).list_resources(
        user_id=current_user.id,
        q=q,
        skill=skill,
        access_model=access_model,
        difficulty=difficulty,
        bookmarked_only=bookmarked_only,
    )


@resources_router.post("/validate-url")
async def validate_resource_url(
    payload: ValidateURLRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    _ = current_user
    return await ResourceLibraryService(session).validate_resource_url(url=payload.url)


@resources_router.put("/{resource_id}/bookmark", response_model=LearningResourceOut)
async def update_resource_bookmark(
    resource_id: uuid.UUID,
    payload: ResourceBookmarkUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LearningResourceOut:
    return await ResourceLibraryService(session).update_bookmark(
        user_id=current_user.id, resource_id=resource_id, payload=payload
    )


@resources_router.post("/{resource_id}/report-broken", response_model=LearningResourceOut)
async def report_broken_resource(
    resource_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LearningResourceOut:
    _ = current_user
    return await ResourceLibraryService(session).report_broken(resource_id=resource_id)


@projects_router.get("", response_model=list[ProjectRecommendationOut])
async def list_project_recommendations(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[ProjectRecommendationOut]:
    rows = await ProjectRecommendationService(session, settings).list_projects(
        user_id=current_user.id
    )
    return [ProjectRecommendationOut.model_validate(r) for r in rows]


@projects_router.post(
    "/recommend", response_model=ProjectRecommendationOut, status_code=status.HTTP_201_CREATED
)
async def recommend_project(
    payload: ProjectGenerateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gateway: Annotated[AIGateway, Depends(get_ai_gateway)],
) -> ProjectRecommendationOut:
    rec = await ProjectRecommendationService(session, settings).generate_project(
        user_id=current_user.id, payload=payload, gateway=gateway
    )
    return ProjectRecommendationOut.model_validate(rec)


@projects_router.post("/{project_id}/add-to-roadmap", response_model=ProjectRecommendationOut)
async def add_project_to_roadmap(
    project_id: uuid.UUID,
    payload: AddProjectToRoadmapRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProjectRecommendationOut:
    rec = await ProjectRecommendationService(session, settings).add_to_roadmap(
        user_id=current_user.id, project_id=project_id, roadmap_id=payload.roadmap_id
    )
    return ProjectRecommendationOut.model_validate(rec)
