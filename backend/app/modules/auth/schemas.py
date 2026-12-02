"""Pydantic schemas for authentication, user settings, and consents."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

PersonaType = Literal["student", "fresher", "intern", "developer", "experienced"]
ThemeType = Literal["dark", "light"]


class RegisterRequest(BaseModel):
    """User registration payload."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=160)
    persona: PersonaType = "developer"
    preferred_language: str = Field(default="en", min_length=2, max_length=10)


class LoginRequest(BaseModel):
    """User login payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Optional JSON fallback for refresh token when not sent via HttpOnly cookie."""

    refresh_token: str | None = None


class ConsentOut(BaseModel):
    """Privacy consent state."""

    model_config = ConfigDict(from_attributes=True)

    consent_type: str
    granted: bool
    updated_at: datetime


class UserOut(BaseModel):
    """Authenticated user DTO (never includes password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    persona: str
    preferred_language: str
    theme_preference: str
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    """Response returned on register, login, and refresh."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class UserUpdateRequest(BaseModel):
    """Mutable user profile preferences."""

    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    persona: PersonaType | None = None
    preferred_language: str | None = Field(default=None, min_length=2, max_length=10)
    theme_preference: ThemeType | None = None


ConsentType = Literal[
    "voice_audio_recording",
    "github_analysis",
    "ai_processing",
    "interview_memory",
    "microphone_speech",
    "external_speech_provider",
]


class ConsentUpdateRequest(BaseModel):
    """Update a single user privacy consent flag."""

    consent_type: ConsentType
    granted: bool
