"""GitHub Portfolio Intelligence API endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.github.client import GitHubClient
from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.github.schemas import (
    GitHubAnalyzeRequest,
    GitHubConnectionDetailOut,
    GitHubConnectionSummaryOut,
    GitHubRepoSelectionUpdateRequest,
    GitHubRepositoryOut,
)
from app.modules.github.service import GitHubService

router = APIRouter(prefix="/github", tags=["github"])


def get_github_client(settings: Annotated[Settings, Depends(get_settings)]) -> GitHubClient:
    """Dependency-injectable GitHub REST client (overridden in offline tests)."""
    return GitHubClient(settings)


class RefreshConnectionRequest(BaseModel):
    selected_repos: list[str] | None = Field(default=None, max_length=15)


@router.get("/connections", response_model=list[GitHubConnectionSummaryOut])
async def list_github_connections(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[GitHubConnectionSummaryOut]:
    return await GitHubService(session, settings).list_connections(user_id=current_user.id)


@router.post(
    "/analyze", response_model=GitHubConnectionDetailOut, status_code=status.HTTP_201_CREATED
)
async def analyze_github_target(
    payload: GitHubAnalyzeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gh_client: Annotated[GitHubClient, Depends(get_github_client)],
) -> GitHubConnectionDetailOut:
    return await GitHubService(session, settings).analyze_target(
        user_id=current_user.id, payload=payload, gh_client=gh_client
    )


@router.get("/connections/{connection_id}", response_model=GitHubConnectionDetailOut)
async def get_github_connection(
    connection_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> GitHubConnectionDetailOut:
    return await GitHubService(session, settings).get_connection(
        user_id=current_user.id, connection_id=connection_id
    )


@router.post("/connections/{connection_id}/refresh", response_model=GitHubConnectionDetailOut)
async def refresh_github_connection(
    connection_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    gh_client: Annotated[GitHubClient, Depends(get_github_client)],
    payload: RefreshConnectionRequest | None = None,
) -> GitHubConnectionDetailOut:
    return await GitHubService(session, settings).refresh_connection(
        user_id=current_user.id,
        connection_id=connection_id,
        selected_repos=payload.selected_repos if payload else None,
        gh_client=gh_client,
    )


@router.patch("/repositories/{repo_id}", response_model=GitHubRepositoryOut)
async def update_repository_selection(
    repo_id: uuid.UUID,
    payload: GitHubRepoSelectionUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> GitHubRepositoryOut:
    return await GitHubService(session, settings).update_repo_selection(
        user_id=current_user.id,
        repo_id=repo_id,
        selected_for_report=payload.selected_for_report,
    )


@router.delete("/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_github_connection(
    connection_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    await GitHubService(session, settings).delete_connection(
        user_id=current_user.id, connection_id=connection_id
    )
