"""User-scoped repository for uploaded resume files."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.resume.models import UploadedResume


class ResumeUploadRepository:
    """Enforces user_id filtering on every uploaded resume query."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_uploads(self, user_id: uuid.UUID) -> list[UploadedResume]:
        stmt = (
            select(UploadedResume)
            .where(UploadedResume.user_id == user_id)
            .order_by(UploadedResume.created_at.desc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_upload(
        self, *, user_id: uuid.UUID, upload_id: uuid.UUID
    ) -> UploadedResume | None:
        stmt = select(UploadedResume).where(
            UploadedResume.id == upload_id, UploadedResume.user_id == user_id
        )
        return await self._session.scalar(stmt)

    async def create_upload(self, upload: UploadedResume) -> UploadedResume:
        self._session.add(upload)
        await self._session.flush()
        return upload

    async def delete_upload(self, upload: UploadedResume) -> None:
        await self._session.delete(upload)
        await self._session.flush()
