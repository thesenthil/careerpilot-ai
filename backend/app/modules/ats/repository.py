"""User-scoped repository for ATS compatibility reports."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ats.models import ATSReport


class ATSReportRepository:
    """Enforces user_id filtering on every ATS report query (zero IDOR)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_reports(self, user_id: uuid.UUID) -> list[ATSReport]:
        stmt = (
            select(ATSReport)
            .where(ATSReport.user_id == user_id)
            .order_by(ATSReport.created_at.desc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_report(self, *, user_id: uuid.UUID, report_id: uuid.UUID) -> ATSReport | None:
        stmt = select(ATSReport).where(ATSReport.id == report_id, ATSReport.user_id == user_id)
        return await self._session.scalar(stmt)

    async def create_report(self, report: ATSReport) -> ATSReport:
        self._session.add(report)
        await self._session.flush()
        return report

    async def delete_report(self, report: ATSReport) -> None:
        await self._session.delete(report)
        await self._session.flush()
