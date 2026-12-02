"""Repository layer for user accounts, refresh tokens, consents, and audit logs."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import AuditLog, ConsentRecord, RefreshToken, User


class AuthRepository:
    """Data-access layer for auth entities."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_user_by_email(self, email: str) -> User | None:
        """Fetch user by case-normalized email."""
        stmt = select(User).where(User.email == email.lower().strip())
        return await self._session.scalar(stmt)

    async def get_user_by_id(self, user_id: uuid.UUID) -> User | None:
        """Fetch user by UUID."""
        stmt = select(User).where(User.id == user_id)
        return await self._session.scalar(stmt)

    async def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        full_name: str,
        persona: str,
        preferred_language: str,
    ) -> User:
        """Persist a new user and default privacy consents (audio recording OFF)."""
        user = User(
            email=email.lower().strip(),
            password_hash=password_hash,
            full_name=full_name.strip(),
            persona=persona,
            preferred_language=preferred_language,
        )
        self._session.add(user)
        await self._session.flush()

        default_consents = [
            ConsentRecord(user_id=user.id, consent_type="voice_audio_recording", granted=False),
            ConsentRecord(user_id=user.id, consent_type="github_analysis", granted=False),
            ConsentRecord(user_id=user.id, consent_type="interview_memory", granted=False),
            ConsentRecord(user_id=user.id, consent_type="microphone_speech", granted=False),
            ConsentRecord(
                user_id=user.id, consent_type="external_speech_provider", granted=False
            ),
            ConsentRecord(user_id=user.id, consent_type="ai_processing", granted=True),
        ]
        self._session.add_all(default_consents)
        await self._session.flush()
        return user

    async def create_refresh_token(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:
        """Store a hashed refresh token."""
        record = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self._session.add(record)
        await self._session.flush()
        return record

    async def get_valid_refresh_token(self, token_hash: str) -> RefreshToken | None:
        """Find an unrevoked, unexpired refresh token by hash."""
        now = datetime.now(UTC)
        stmt = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        return await self._session.scalar(stmt)

    async def revoke_refresh_token(self, token_hash: str) -> None:
        """Revoke a refresh token if it exists."""
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        record = await self._session.scalar(stmt)
        if record is not None and record.revoked_at is None:
            record.revoked_at = datetime.now(UTC)
            await self._session.flush()

    async def list_consents(self, user_id: uuid.UUID) -> list[ConsentRecord]:
        """List all consent records belonging to user_id."""
        stmt = select(ConsentRecord).where(ConsentRecord.user_id == user_id)
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def upsert_consent(
        self,
        *,
        user_id: uuid.UUID,
        consent_type: str,
        granted: bool,
    ) -> ConsentRecord:
        """Create or update a user's consent flag."""
        stmt = select(ConsentRecord).where(
            ConsentRecord.user_id == user_id,
            ConsentRecord.consent_type == consent_type,
        )
        record = await self._session.scalar(stmt)
        if record is None:
            record = ConsentRecord(user_id=user_id, consent_type=consent_type, granted=granted)
            self._session.add(record)
        else:
            record.granted = granted
        await self._session.flush()
        return record

    async def record_audit(
        self,
        *,
        user_id: uuid.UUID | None,
        trace_id: str,
        action: str,
        resource_type: str,
        resource_id: uuid.UUID | None = None,
        metadata_json: dict[str, object] | None = None,
    ) -> None:
        """Write a PII-free audit entry."""
        entry = AuditLog(
            user_id=user_id,
            trace_id=trace_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_json=metadata_json or {},
        )
        self._session.add(entry)
        await self._session.flush()
