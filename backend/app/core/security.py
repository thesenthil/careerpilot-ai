"""Argon2id password hashing, JWT tokens, and current-user dependency."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.exceptions import UnauthorizedError
from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository

_password_hasher = PasswordHasher()
_bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return str(_password_hasher.hash(password))


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return bool(_password_hasher.verify(password_hash, password))
    except VerifyMismatchError:
        return False


def create_access_token(*, user_id: uuid.UUID, settings: Settings) -> str:
    """Issue a short-lived HS256 JWT access token."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return str(jwt.encode(payload, settings.secret_key, algorithm="HS256"))


def decode_access_token(*, token: str, settings: Settings) -> uuid.UUID:
    """Decode and validate an access JWT, returning the subject user UUID."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid or expired access token.") from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Invalid access token claims.")

    try:
        return uuid.UUID(str(payload["sub"]))
    except ValueError as exc:
        raise UnauthorizedError("Invalid subject claim.") from exc


def generate_refresh_token() -> str:
    """Create a cryptographically random opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Return deterministic SHA-256 hex digest for refresh token storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    """Resolve authenticated User from Bearer JWT; never swallows missing/invalid auth."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer authentication credentials.")

    user_id = decode_access_token(token=credentials.credentials, settings=settings)
    repo = AuthRepository(session)
    user = await repo.get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is unavailable.")
    return user
