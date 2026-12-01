"""Authentication endpoints (register, login, refresh, logout)."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.modules.auth.schemas import AuthResponse, LoginRequest, RefreshRequest, RegisterRequest
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE_NAME = "cp_refresh_token"


def _set_refresh_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthResponse:
    """Register a new user account and default Master Profile."""
    auth_resp, raw_refresh = await AuthService(session, settings).register(payload)
    _set_refresh_cookie(response, raw_refresh, settings)
    return auth_resp


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthResponse:
    """Authenticate an existing user."""
    auth_resp, raw_refresh = await AuthService(session, settings).login(payload)
    _set_refresh_cookie(response, raw_refresh, settings)
    return auth_resp


@router.post("/refresh", response_model=AuthResponse)
async def refresh_token(
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    cp_refresh_token: Annotated[str | None, Cookie()] = None,
    body: RefreshRequest | None = None,
) -> AuthResponse:
    """Rotate refresh cookie and issue a fresh access token."""
    raw = cp_refresh_token or (body.refresh_token if body else None)
    auth_resp, new_refresh = await AuthService(session, settings).refresh(raw)
    _set_refresh_cookie(response, new_refresh, settings)
    return auth_resp


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    cp_refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    """Revoke active refresh token and clear auth cookie."""
    await AuthService(session, settings).logout(cp_refresh_token)
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
