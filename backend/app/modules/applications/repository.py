"""Repository for user-scoped Smart Application Tracker & Copilot Documents."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.applications.models import Application, CopilotDocument


class ApplicationsRepository:
    """Strict user_id-filtered async persistence for applications and Copilot drafts."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # --- Copilot Documents ---

    async def list_copilot_documents(
        self,
        *,
        user_id: uuid.UUID,
        job_posting_id: uuid.UUID | None = None,
        application_id: uuid.UUID | None = None,
    ) -> list[CopilotDocument]:
        stmt = select(CopilotDocument).where(CopilotDocument.user_id == user_id)
        if job_posting_id is not None:
            stmt = stmt.where(CopilotDocument.job_posting_id == job_posting_id)
        if application_id is not None:
            stmt = stmt.where(CopilotDocument.application_id == application_id)
        stmt = stmt.order_by(
            CopilotDocument.updated_at.desc(), CopilotDocument.version_number.desc()
        )
        res = await self._session.scalars(stmt)
        return list(res.all())

    async def get_copilot_document(
        self, *, user_id: uuid.UUID, doc_id: uuid.UUID
    ) -> CopilotDocument | None:
        stmt = select(CopilotDocument).where(
            CopilotDocument.id == doc_id,
            CopilotDocument.user_id == user_id,
        )
        return await self._session.scalar(stmt)

    async def list_copilot_versions(
        self, *, user_id: uuid.UUID, root_document_id: uuid.UUID
    ) -> list[CopilotDocument]:
        stmt = (
            select(CopilotDocument)
            .where(
                CopilotDocument.user_id == user_id,
                CopilotDocument.root_document_id == root_document_id,
            )
            .order_by(CopilotDocument.version_number.desc())
        )
        res = await self._session.scalars(stmt)
        return list(res.all())

    async def create_copilot_document(self, doc: CopilotDocument) -> CopilotDocument:
        self._session.add(doc)
        await self._session.flush()
        if doc.root_document_id is None:
            doc.root_document_id = doc.id
            await self._session.flush()
        return doc

    async def delete_copilot_document(self, doc: CopilotDocument) -> None:
        await self._session.delete(doc)
        await self._session.flush()

    # --- Applications Tracker ---

    async def list_applications(
        self,
        *,
        user_id: uuid.UUID,
        status: str = "",
        q: str = "",
    ) -> list[Application]:
        stmt = select(Application).where(Application.user_id == user_id)
        if status.strip():
            stmt = stmt.where(Application.status == status.strip().lower())
        if q.strip():
            like_q = f"%{q.strip().lower()}%"
            stmt = stmt.where(
                func.lower(Application.company_name).like(like_q)
                | func.lower(Application.role_title).like(like_q)
            )
        stmt = stmt.order_by(Application.updated_at.desc())
        res = await self._session.scalars(stmt)
        return list(res.all())

    async def get_application(
        self, *, user_id: uuid.UUID, application_id: uuid.UUID
    ) -> Application | None:
        stmt = select(Application).where(
            Application.id == application_id,
            Application.user_id == user_id,
        )
        return await self._session.scalar(stmt)

    async def get_application_by_job(
        self, *, user_id: uuid.UUID, job_posting_id: uuid.UUID
    ) -> Application | None:
        stmt = select(Application).where(
            Application.user_id == user_id,
            Application.job_posting_id == job_posting_id,
        )
        return await self._session.scalar(stmt)

    async def count_documents_for_applications(
        self, *, user_id: uuid.UUID, apps: list[Application]
    ) -> dict[uuid.UUID, int]:
        if not apps:
            return {}
        app_ids = {a.id for a in apps}
        job_ids = {a.job_posting_id for a in apps if a.job_posting_id is not None}
        stmt = select(
            CopilotDocument.id,
            CopilotDocument.application_id,
            CopilotDocument.job_posting_id,
        ).where(CopilotDocument.user_id == user_id)
        rows = (await self._session.execute(stmt)).all()
        docs_per_app: dict[uuid.UUID, set[uuid.UUID]] = {aid: set() for aid in app_ids}
        job_to_apps: dict[uuid.UUID, list[uuid.UUID]] = {jid: [] for jid in job_ids}
        for app in apps:
            if app.job_posting_id is not None:
                job_to_apps[app.job_posting_id].append(app.id)
        for doc_id, app_id, job_id in rows:
            if app_id in docs_per_app:
                docs_per_app[app_id].add(doc_id)
            if job_id in job_to_apps:
                for target_app_id in job_to_apps[job_id]:
                    docs_per_app[target_app_id].add(doc_id)
        return {aid: len(dids) for aid, dids in docs_per_app.items()}

    async def create_application(self, app: Application) -> Application:
        self._session.add(app)
        await self._session.flush()
        return app

    async def delete_application(self, app: Application) -> None:
        await self._session.delete(app)
        await self._session.flush()
