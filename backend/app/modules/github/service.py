"""Service layer for GitHub Portfolio Intelligence & Repository Analysis."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.github.client import GitHubClient
from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.modules.auth.repository import AuthRepository
from app.modules.github.analyzer import analyze_repository_snapshot
from app.modules.github.models import GitHubConnection, GitHubRepository
from app.modules.github.repository import GitHubRepositoryStore
from app.modules.github.schemas import (
    GitHubAnalyzeRequest,
    GitHubConnectionDetailOut,
    GitHubConnectionSummaryOut,
    GitHubRepositoryOut,
)
from app.modules.profile.repository import ProfileRepository


def _to_connection_summary(conn: GitHubConnection) -> GitHubConnectionSummaryOut:
    return GitHubConnectionSummaryOut(
        id=conn.id,
        profile_id=conn.profile_id,
        github_username=conn.github_username,
        input_target=conn.input_target,
        profile_url=conn.profile_url,
        display_name=conn.display_name,
        bio=conn.bio,
        avatar_url=conn.avatar_url,
        public_repos_count=conn.public_repos_count,
        followers_count=conn.followers_count,
        following_count=conn.following_count,
        profile_metadata_json=dict(conn.profile_metadata_json or {}),
        repo_count=len(conn.repositories),
        last_synced_at=conn.last_synced_at,
        created_at=conn.created_at,
    )


def _to_connection_detail(conn: GitHubConnection) -> GitHubConnectionDetailOut:
    summary = _to_connection_summary(conn)
    return GitHubConnectionDetailOut(
        **summary.model_dump(),
        repositories=[GitHubRepositoryOut.model_validate(r) for r in conn.repositories],
    )


class GitHubService:
    """Orchestrates public GitHub profile discovery, bounded repo inspection & persistence."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings
        self._repo = GitHubRepositoryStore(session)
        self._profile_repo = ProfileRepository(session)
        self._auth_repo = AuthRepository(session)

    async def list_connections(self, *, user_id: uuid.UUID) -> list[GitHubConnectionSummaryOut]:
        rows = await self._repo.list_connections(user_id)
        return [_to_connection_summary(c) for c in rows]

    async def get_connection(
        self, *, user_id: uuid.UUID, connection_id: uuid.UUID
    ) -> GitHubConnectionDetailOut:
        conn = await self._repo.get_connection(user_id=user_id, connection_id=connection_id)
        if conn is None:
            raise NotFoundError("GitHub connection not found.")
        return _to_connection_detail(conn)

    async def analyze_target(
        self,
        *,
        user_id: uuid.UUID,
        payload: GitHubAnalyzeRequest,
        gh_client: GitHubClient | None = None,
    ) -> GitHubConnectionDetailOut:
        if payload.profile_id is not None:
            prof = await self._profile_repo.get_profile(
                user_id=user_id, profile_id=payload.profile_id
            )
            if prof is None:
                raise NotFoundError("Master profile not found.")

        client = gh_client or GitHubClient(self._settings)
        user_snap, repo_snaps = await client.inspect_target(
            raw_target=payload.github_target,
            selected_repos=payload.selected_repos,
            max_repos=payload.max_repos,
        )

        now = datetime.now(UTC)
        conn = await self._repo.get_connection_by_username(
            user_id=user_id, github_username=user_snap.username.lower()
        )
        metadata = {
            "company": user_snap.company,
            "location": user_snap.location,
            "blog_url": user_snap.blog_url,
            "selected_repos": payload.selected_repos,
        }
        if conn is None:
            conn = GitHubConnection(
                user_id=user_id,
                profile_id=payload.profile_id,
                github_username=user_snap.username.lower(),
                input_target=payload.github_target.strip()[:320],
                profile_url=user_snap.profile_url,
                display_name=user_snap.display_name[:160],
                bio=user_snap.bio,
                avatar_url=user_snap.avatar_url,
                public_repos_count=user_snap.public_repos_count,
                followers_count=user_snap.followers_count,
                following_count=user_snap.following_count,
                profile_metadata_json=metadata,
                last_synced_at=now,
            )
            await self._repo.create_connection(conn)
        else:
            if payload.profile_id is not None:
                conn.profile_id = payload.profile_id
            conn.input_target = payload.github_target.strip()[:320]
            conn.profile_url = user_snap.profile_url
            conn.display_name = user_snap.display_name[:160]
            conn.bio = user_snap.bio
            conn.avatar_url = user_snap.avatar_url
            conn.public_repos_count = user_snap.public_repos_count
            conn.followers_count = user_snap.followers_count
            conn.following_count = user_snap.following_count
            conn.profile_metadata_json = metadata
            conn.last_synced_at = now
            await self._session.flush()

        new_repos: list[GitHubRepository] = []
        for snap in repo_snaps:
            intel = analyze_repository_snapshot(snap)
            new_repos.append(
                GitHubRepository(
                    connection_id=conn.id,
                    user_id=user_id,
                    repo_full_name=snap.repo_full_name[:200],
                    repo_name=snap.repo_name[:120],
                    html_url=snap.html_url[:400],
                    homepage_url=snap.homepage_url[:320],
                    description=snap.description,
                    primary_language=snap.primary_language[:60],
                    languages_json=snap.languages,
                    topics=snap.topics,
                    license_spdx=snap.license_spdx[:60],
                    is_fork=snap.is_fork,
                    is_private=snap.is_private,
                    stars_count=snap.stars_count,
                    forks_count=snap.forks_count,
                    has_readme=snap.has_readme,
                    has_tests=snap.has_tests,
                    has_ci=snap.has_ci,
                    has_docker=snap.has_docker,
                    readme_excerpt=intel.readme_excerpt,
                    inspected_files_json=intel.inspected_files_meta,
                    detected_stack_json=intel.detected_stack,
                    architecture_notes_json=intel.architecture_notes,
                    security_hygiene_json=intel.security_hygiene,
                    documentation_summary_json=intel.documentation_summary,
                    evidence_items_json=intel.evidence_items,
                    injection_flagged=snap.injection_flagged,
                    selected_for_report=True,
                    pushed_at=snap.pushed_at,
                    analyzed_at=now,
                )
            )

        await self._repo.replace_repositories(connection=conn, new_repos=new_repos)
        loaded = await self._repo.get_connection(user_id=user_id, connection_id=conn.id)
        assert loaded is not None
        return _to_connection_detail(loaded)

    async def refresh_connection(
        self,
        *,
        user_id: uuid.UUID,
        connection_id: uuid.UUID,
        selected_repos: list[str] | None = None,
        gh_client: GitHubClient | None = None,
    ) -> GitHubConnectionDetailOut:
        conn = await self._repo.get_connection(user_id=user_id, connection_id=connection_id)
        if conn is None:
            raise NotFoundError("GitHub connection not found.")
        repos_filter = (
            selected_repos
            if selected_repos is not None
            else [str(x) for x in (conn.profile_metadata_json or {}).get("selected_repos", [])]
        )
        return await self.analyze_target(
            user_id=user_id,
            payload=GitHubAnalyzeRequest(
                github_target=conn.input_target or conn.github_username,
                profile_id=conn.profile_id,
                selected_repos=repos_filter,
                max_repos=self._settings.github_max_repos,
            ),
            gh_client=gh_client,
        )

    async def update_repo_selection(
        self, *, user_id: uuid.UUID, repo_id: uuid.UUID, selected_for_report: bool
    ) -> GitHubRepositoryOut:
        repo = await self._repo.get_repo(user_id=user_id, repo_id=repo_id)
        if repo is None:
            raise NotFoundError("GitHub repository snapshot not found.")
        repo.selected_for_report = selected_for_report
        await self._session.flush()
        return GitHubRepositoryOut.model_validate(repo)

    async def delete_connection(self, *, user_id: uuid.UUID, connection_id: uuid.UUID) -> None:
        conn = await self._repo.get_connection(user_id=user_id, connection_id=connection_id)
        if conn is None:
            raise NotFoundError("GitHub connection not found.")
        await self._repo.delete_connection(conn)
