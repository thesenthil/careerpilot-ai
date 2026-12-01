"""User-scoped async persistence for GitHub connections, repo snapshots & portfolio reports."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.github.models import GitHubConnection, GitHubRepository, PortfolioReport


class GitHubRepositoryStore:
    """Strict user_id-scoped repository for GitHub Portfolio Intelligence."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_connections(self, user_id: uuid.UUID) -> list[GitHubConnection]:
        stmt = (
            select(GitHubConnection)
            .where(GitHubConnection.user_id == user_id)
            .options(selectinload(GitHubConnection.repositories))
            .order_by(GitHubConnection.last_synced_at.desc())
        )
        res = await self._session.scalars(stmt)
        return list(res.all())

    async def get_connection(
        self, *, user_id: uuid.UUID, connection_id: uuid.UUID
    ) -> GitHubConnection | None:
        stmt = (
            select(GitHubConnection)
            .where(GitHubConnection.id == connection_id, GitHubConnection.user_id == user_id)
            .options(
                selectinload(GitHubConnection.repositories),
                selectinload(GitHubConnection.reports),
            )
            .execution_options(populate_existing=True)
        )
        return await self._session.scalar(stmt)

    async def get_connection_by_username(
        self, *, user_id: uuid.UUID, github_username: str
    ) -> GitHubConnection | None:
        stmt = (
            select(GitHubConnection)
            .where(
                GitHubConnection.user_id == user_id,
                GitHubConnection.github_username == github_username.lower(),
            )
            .options(selectinload(GitHubConnection.repositories))
        )
        return await self._session.scalar(stmt)

    async def get_repo(
        self, *, user_id: uuid.UUID, repo_id: uuid.UUID
    ) -> GitHubRepository | None:
        stmt = select(GitHubRepository).where(
            GitHubRepository.id == repo_id, GitHubRepository.user_id == user_id
        )
        return await self._session.scalar(stmt)

    async def create_connection(self, conn: GitHubConnection) -> GitHubConnection:
        self._session.add(conn)
        await self._session.flush()
        return conn

    async def replace_repositories(
        self, *, connection: GitHubConnection, new_repos: list[GitHubRepository]
    ) -> None:
        await self._session.execute(
            delete(GitHubRepository).where(GitHubRepository.connection_id == connection.id)
        )
        if new_repos:
            self._session.add_all(new_repos)
        await self._session.flush()
        self._session.expire(connection, ["repositories"])

    async def delete_connection(self, conn: GitHubConnection) -> None:
        await self._session.delete(conn)
        await self._session.flush()

    # --- Portfolio Reports (Phase 4B) ---

    async def list_reports(
        self, *, user_id: uuid.UUID, connection_id: uuid.UUID | None = None
    ) -> list[PortfolioReport]:
        stmt = select(PortfolioReport).where(PortfolioReport.user_id == user_id)
        if connection_id is not None:
            stmt = stmt.where(PortfolioReport.connection_id == connection_id)
        stmt = stmt.order_by(PortfolioReport.created_at.desc())
        res = await self._session.scalars(stmt)
        return list(res.all())

    async def get_report(
        self, *, user_id: uuid.UUID, report_id: uuid.UUID
    ) -> PortfolioReport | None:
        stmt = select(PortfolioReport).where(
            PortfolioReport.id == report_id, PortfolioReport.user_id == user_id
        )
        return await self._session.scalar(stmt)

    async def create_report(self, report: PortfolioReport) -> PortfolioReport:
        self._session.add(report)
        await self._session.flush()
        return report
