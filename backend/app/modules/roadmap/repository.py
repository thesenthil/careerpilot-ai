"""User-scoped async persistence for Roadmaps, Resources, Bookmarks, Projects & Progress."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.roadmap.models import (
    LearningProgressEvent,
    LearningResource,
    LearningRoadmap,
    LearningTask,
    ProjectRecommendation,
    ResourceBookmark,
    RoadmapMilestone,
    RoadmapVersion,
)


class RoadmapRepository:
    """Strict user_id-scoped persistence across Phase 4D-4G learning models."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_roadmaps(self, user_id: uuid.UUID) -> list[LearningRoadmap]:
        stmt = (
            select(LearningRoadmap)
            .where(LearningRoadmap.user_id == user_id)
            .order_by(LearningRoadmap.updated_at.desc())
        )
        return list((await self._session.scalars(stmt)).all())

    async def get_roadmap(
        self, *, user_id: uuid.UUID, roadmap_id: uuid.UUID
    ) -> LearningRoadmap | None:
        stmt = (
            select(LearningRoadmap)
            .where(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == user_id)
            .options(
                selectinload(LearningRoadmap.milestones),
                selectinload(LearningRoadmap.tasks),
                selectinload(LearningRoadmap.versions),
            )
            .execution_options(populate_existing=True)
        )
        return await self._session.scalar(stmt)

    async def create_roadmap(self, roadmap: LearningRoadmap) -> LearningRoadmap:
        self._session.add(roadmap)
        await self._session.flush()
        loaded = await self.get_roadmap(user_id=roadmap.user_id, roadmap_id=roadmap.id)
        assert loaded is not None
        return loaded

    async def replace_future_plan(
        self,
        *,
        roadmap: LearningRoadmap,
        milestones: list[RoadmapMilestone],
        tasks_to_add: list[LearningTask],
        delete_incomplete_only: bool,
    ) -> None:
        if delete_incomplete_only:
            await self._session.execute(
                delete(LearningTask).where(
                    LearningTask.roadmap_id == roadmap.id,
                    LearningTask.status != "completed",
                )
            )
        else:
            await self._session.execute(
                delete(LearningTask).where(LearningTask.roadmap_id == roadmap.id)
            )
        await self._session.execute(
            delete(RoadmapMilestone).where(RoadmapMilestone.roadmap_id == roadmap.id)
        )
        await self._session.flush()
        if milestones:
            self._session.add_all(milestones)
            await self._session.flush()
        if tasks_to_add:
            self._session.add_all(tasks_to_add)
        await self._session.flush()
        self._session.expire(roadmap, ["milestones", "tasks", "versions"])

    async def get_task(
        self, *, user_id: uuid.UUID, roadmap_id: uuid.UUID, task_id: uuid.UUID
    ) -> LearningTask | None:
        stmt = select(LearningTask).where(
            LearningTask.id == task_id,
            LearningTask.roadmap_id == roadmap_id,
            LearningTask.user_id == user_id,
        )
        return await self._session.scalar(stmt)

    async def delete_roadmap(self, roadmap: LearningRoadmap) -> None:
        await self._session.delete(roadmap)
        await self._session.flush()

    async def add_version(self, version: RoadmapVersion) -> None:
        self._session.add(version)
        await self._session.flush()

    async def log_event(self, event: LearningProgressEvent) -> None:
        self._session.add(event)
        await self._session.flush()

    async def list_progress_events(self, user_id: uuid.UUID) -> list[LearningProgressEvent]:
        stmt = (
            select(LearningProgressEvent)
            .where(LearningProgressEvent.user_id == user_id)
            .order_by(LearningProgressEvent.created_at.desc())
            .limit(50)
        )
        return list((await self._session.scalars(stmt)).all())

    async def list_user_tasks(self, user_id: uuid.UUID) -> list[LearningTask]:
        stmt = select(LearningTask).where(LearningTask.user_id == user_id)
        return list((await self._session.scalars(stmt)).all())

    # --- Learning Resources & Bookmarks (4E) ---

    async def list_resources(self) -> list[LearningResource]:
        stmt = select(LearningResource).order_by(LearningResource.title.asc())
        return list((await self._session.scalars(stmt)).all())

    async def get_resource(self, resource_id: uuid.UUID) -> LearningResource | None:
        return await self._session.scalar(
            select(LearningResource).where(LearningResource.id == resource_id)
        )

    async def get_resource_by_slug(self, slug: str) -> LearningResource | None:
        return await self._session.scalar(
            select(LearningResource).where(LearningResource.slug == slug)
        )

    async def list_user_bookmarks(self, user_id: uuid.UUID) -> dict[uuid.UUID, ResourceBookmark]:
        stmt = select(ResourceBookmark).where(ResourceBookmark.user_id == user_id)
        rows = list((await self._session.scalars(stmt)).all())
        return {b.resource_id: b for b in rows}

    async def get_bookmark(
        self, *, user_id: uuid.UUID, resource_id: uuid.UUID
    ) -> ResourceBookmark | None:
        return await self._session.scalar(
            select(ResourceBookmark).where(
                ResourceBookmark.user_id == user_id,
                ResourceBookmark.resource_id == resource_id,
            )
        )

    # --- Project Recommendations (4E) ---

    async def list_projects(self, user_id: uuid.UUID) -> list[ProjectRecommendation]:
        stmt = (
            select(ProjectRecommendation)
            .where(ProjectRecommendation.user_id == user_id)
            .order_by(ProjectRecommendation.created_at.desc())
        )
        return list((await self._session.scalars(stmt)).all())

    async def get_project(
        self, *, user_id: uuid.UUID, project_id: uuid.UUID
    ) -> ProjectRecommendation | None:
        return await self._session.scalar(
            select(ProjectRecommendation).where(
                ProjectRecommendation.id == project_id,
                ProjectRecommendation.user_id == user_id,
            )
        )
