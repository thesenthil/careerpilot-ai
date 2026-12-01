"""Authentication and user account business logic."""

from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.telemetry import get_trace_id
from app.modules.auth.models import ConsentRecord, User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import (
    AuthResponse,
    ConsentUpdateRequest,
    LoginRequest,
    RegisterRequest,
    UserOut,
    UserUpdateRequest,
)
from app.modules.profile.repository import ProfileRepository


class AuthService:
    """Orchestrates registration, login, refresh rotation, and user preferences."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._repo = AuthRepository(session)
        self._profile_repo = ProfileRepository(session)
        self._session = session
        self._settings = settings

    async def register(self, payload: RegisterRequest) -> tuple[AuthResponse, str]:
        """Register a user, create default profile & consents, and issue tokens."""
        existing = await self._repo.get_user_by_email(payload.email)
        if existing is not None:
            raise ConflictError("An account with this email already exists.")

        user = await self._repo.create_user(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            persona=payload.persona,
            preferred_language=payload.preferred_language,
        )

        # Create initial default profile seeded with user's contact email (never fake skills/jobs)
        await self._profile_repo.create_profile(
            user_id=user.id,
            name="Master Profile",
            is_default=True,
            headline="",
            summary="",
            contact_json={
                "full_name": user.full_name,
                "email": user.email,
                "phone": "",
                "location": "",
                "linkedin_url": "",
                "github_url": "",
                "portfolio_url": "",
                "website_url": "",
            },
            career_preferences_json={
                "desired_locations": [],
                "work_modes": [],
                "employment_types": [],
                "target_salary_currency": "USD",
                "target_salary_min": None,
                "availability": "",
                "relocation_open": False,
            },
            target_roles=[],
            experience_level="student" if payload.persona in ("student", "intern") else "entry",
        )

        await self._repo.record_audit(
            user_id=user.id,
            trace_id=get_trace_id(),
            action="user.registered",
            resource_type="user",
            resource_id=user.id,
        )
        return await self._issue_tokens(user)

    async def login(self, payload: LoginRequest) -> tuple[AuthResponse, str]:
        """Authenticate credentials and issue access + rotated refresh tokens."""
        user = await self._repo.get_user_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise UnauthorizedError("Invalid email or password.")
        if not user.is_active:
            raise UnauthorizedError("User account is disabled.")

        await self._repo.record_audit(
            user_id=user.id,
            trace_id=get_trace_id(),
            action="user.logged_in",
            resource_type="user",
            resource_id=user.id,
        )
        return await self._issue_tokens(user)

    async def refresh(self, raw_refresh_token: str | None) -> tuple[AuthResponse, str]:
        """Validate and rotate an opaque refresh token."""
        if not raw_refresh_token:
            raise UnauthorizedError("Refresh token missing.")

        token_hash = hash_refresh_token(raw_refresh_token)
        stored = await self._repo.get_valid_refresh_token(token_hash)
        if stored is None:
            raise UnauthorizedError("Refresh token is invalid or expired.")

        user = await self._repo.get_user_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("User account is unavailable.")

        await self._repo.revoke_refresh_token(token_hash)
        return await self._issue_tokens(user)

    async def logout(self, raw_refresh_token: str | None) -> None:
        """Revoke the supplied refresh token."""
        if raw_refresh_token:
            await self._repo.revoke_refresh_token(hash_refresh_token(raw_refresh_token))

    async def update_user(self, *, user: User, payload: UserUpdateRequest) -> User:
        """Update user profile settings."""
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.persona is not None:
            user.persona = payload.persona
        if payload.preferred_language is not None:
            user.preferred_language = payload.preferred_language
        if payload.theme_preference is not None:
            user.theme_preference = payload.theme_preference
        await self._session.flush()
        return user

    async def list_consents(self, user: User) -> list[ConsentRecord]:
        return await self._repo.list_consents(user.id)

    async def update_consent(self, *, user: User, payload: ConsentUpdateRequest) -> ConsentRecord:
        record = await self._repo.upsert_consent(
            user_id=user.id,
            consent_type=payload.consent_type,
            granted=payload.granted,
        )
        await self._repo.record_audit(
            user_id=user.id,
            trace_id=get_trace_id(),
            action=f"consent.{payload.consent_type}.{'granted' if payload.granted else 'revoked'}",
            resource_type="consent",
            resource_id=record.id,
        )
        return record

    async def _issue_tokens(self, user: User) -> tuple[AuthResponse, str]:
        access_token = create_access_token(user_id=user.id, settings=self._settings)
        raw_refresh = generate_refresh_token()
        expires_at = datetime.now(UTC) + timedelta(days=self._settings.refresh_token_expire_days)
        await self._repo.create_refresh_token(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=expires_at,
        )
        auth_response = AuthResponse(
            access_token=access_token,
            expires_in=self._settings.access_token_expire_minutes * 60,
            user=UserOut.model_validate(user),
        )
        return auth_response, raw_refresh
