"""User-scoped async persistence for Skill Gap Reports & Items."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.skills.models import SkillGapReport


class SkillsRepository:
    """Strict user_id-scoped repository for Skill Gap reports."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_reports(self, user_id: uuid.UUID) -> list[SkillGapReport]:
        stmt = (
            select(SkillGapReport)
            .where(SkillGapReport.user_id == user_id)
            .options(selectinload(SkillGapReport.items))
            .order_by(SkillGapReport.created_at.desc())
        )
        res = await self._session.scalars(stmt)
        return list(res.all())

    async def get_report(
        self, *, user_id: uuid.UUID, report_id: uuid.UUID
    ) -> SkillGapReport | None:
        stmt = (
            select(SkillGapReport)
            .where(SkillGapReport.id == report_id, SkillGapReport.user_id == user_id)
            .options(selectinload(SkillGapReport.items))
            .execution_options(populate_existing=True)
        )
        return await self._session.scalar(stmt)

    async def create_report(self, report: SkillGapReport) -> SkillGapReport:
        self._session.add(report)
        await self._session.flush()
        loaded = await self.get_report(user_id=report.user_id, report_id=report.id)
        assert loaded is not None
        return loaded

    async def delete_report(self, report: SkillGapReport) -> None:
        await self._session.delete(report)
        await self._session.flush()
