"""Current user settings and privacy consent endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    ConsentOut,
    ConsentUpdateRequest,
    UserOut,
    UserUpdateRequest,
)
from app.modules.auth.service import AuthService

router = APIRouter(tags=["users"])


@router.get("/users/me", response_model=UserOut)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> UserOut:
    """Return authenticated user profile and preferences."""
    return UserOut.model_validate(current_user)


@router.patch("/users/me", response_model=UserOut)
async def update_me(
    payload: UserUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> UserOut:
    """Update authenticated user preferences (persona, theme, language)."""
    updated = await AuthService(session, settings).update_user(user=current_user, payload=payload)
    return UserOut.model_validate(updated)


@router.get("/privacy/consents", response_model=list[ConsentOut])
async def list_consents(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[ConsentOut]:
    """List explicit privacy consent states for the authenticated user."""
    records = await AuthService(session, settings).list_consents(current_user)
    return [ConsentOut.model_validate(r) for r in records]


@router.put("/privacy/consents", response_model=ConsentOut)
async def update_consent(
    payload: ConsentUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ConsentOut:
    """Grant or revoke an explicit privacy consent."""
    record = await AuthService(session, settings).update_consent(user=current_user, payload=payload)
    return ConsentOut.model_validate(record)
