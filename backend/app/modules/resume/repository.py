"""User-scoped repositories for uploaded resumes, authored resumes, and versions."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.resume.models import Resume, ResumeVersion, UploadedResume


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


class ResumeBuilderRepository:
    """Enforces user_id ownership on every resume and resume_version query."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_resumes(self, user_id: uuid.UUID) -> list[Resume]:
        stmt = select(Resume).where(Resume.user_id == user_id).order_by(Resume.updated_at.desc())
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_resume(self, *, user_id: uuid.UUID, resume_id: uuid.UUID) -> Resume | None:
        stmt = select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id)
        return await self._session.scalar(stmt)

    async def create_resume(self, resume: Resume) -> Resume:
        self._session.add(resume)
        await self._session.flush()
        return resume

    async def delete_resume(self, resume: Resume) -> None:
        await self._session.delete(resume)
        await self._session.flush()

    async def list_versions(
        self, *, user_id: uuid.UUID, resume_id: uuid.UUID
    ) -> list[ResumeVersion]:
        stmt = (
            select(ResumeVersion)
            .join(Resume, ResumeVersion.resume_id == Resume.id)
            .where(Resume.id == resume_id, Resume.user_id == user_id)
            .order_by(ResumeVersion.version_number.desc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_version(
        self, *, user_id: uuid.UUID, resume_id: uuid.UUID, version_id: uuid.UUID
    ) -> ResumeVersion | None:
        stmt = (
            select(ResumeVersion)
            .join(Resume, ResumeVersion.resume_id == Resume.id)
            .where(
                ResumeVersion.id == version_id,
                Resume.id == resume_id,
                Resume.user_id == user_id,
            )
        )
        return await self._session.scalar(stmt)

    async def next_version_number(self, resume_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.max(ResumeVersion.version_number), 0)).where(
            ResumeVersion.resume_id == resume_id
        )
        current_max = await self._session.scalar(stmt)
        return int(current_max or 0) + 1

    async def create_version(self, version: ResumeVersion) -> ResumeVersion:
        self._session.add(version)
        await self._session.flush()
        return version
