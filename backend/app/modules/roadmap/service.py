"""Service layer for Personalized Learning Roadmaps, Tasks, Versioning, and Progress."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.ai.schemas import RoadmapRefinementAI
from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.modules.auth.repository import AuthRepository
from app.modules.profile.repository import ProfileRepository
from app.modules.roadmap.models import (
    LearningProgressEvent,
    LearningRoadmap,
    LearningTask,
    RoadmapMilestone,
    RoadmapVersion,
)
from app.modules.roadmap.planner import generate_deterministic_roadmap
from app.modules.roadmap.repository import RoadmapRepository
from app.modules.roadmap.schemas import (
    LearningTaskCreateRequest,
    LearningTaskUpdateRequest,
    RoadmapCreateRequest,
    RoadmapRegenerateRequest,
    RoadmapUpdateRequest,
)
from app.modules.skills.models import SkillGapReport
from app.modules.skills.repository import SkillsRepository


class RoadmapService:
    """Prerequisite-aware personalized study roadmap lifecycle & version management."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings
        self._repo = RoadmapRepository(session)
        self._profile_repo = ProfileRepository(session)
        self._skills_repo = SkillsRepository(session)
        self._auth_repo = AuthRepository(session)

    async def list_roadmaps(self, *, user_id: uuid.UUID) -> list[LearningRoadmap]:
        return await self._repo.list_roadmaps(user_id)

    async def get_roadmap(
        self, *, user_id: uuid.UUID, roadmap_id: uuid.UUID
    ) -> LearningRoadmap:
        rm = await self._repo.get_roadmap(user_id=user_id, roadmap_id=roadmap_id)
        if rm is None:
            raise NotFoundError("Learning roadmap not found.")
        return rm

    async def _maybe_refine_with_ai(
        self,
        *,
        user_id: uuid.UUID,
        target_role: str,
        learning_mode: str,
        duration_days: int,
        milestones: list[RoadmapMilestone],
        use_ai: bool,
        gateway: AIGateway | None,
    ) -> tuple[str, str]:
        if not use_ai or not milestones:
            return "deterministic", ""
        consents_list = await self._auth_repo.list_consents(user_id)
        consents = {c.consent_type: c.granted for c in consents_list}
        if not bool(consents.get("ai_processing", False)) or gateway is None:
            return "deterministic", ""
        digest = [
            {
                "phase_number": m.phase_number,
                "title": m.title,
                "skills": m.skills_covered,
                "hours": m.estimated_hours,
            }
            for m in milestones
        ]
        try:
            ai_res = await gateway.generate_structured(
                session=self._session,
                user_id=user_id,
                action="roadmap_refine",
                system_prompt=(
                    "You are CareerPilot AI Learning Advisor. Refine milestone titles and "
                    "supportive learning objectives for the given prerequisites & weekly schedule. "
                    "NEVER alter duration, invent certificates, or claim guaranteed job placement."
                ),
                user_prompt=(
                    f"Target Role: {target_role}\nMode: {learning_mode}\n"
                    f"Duration Days: {duration_days}\nMilestones: {digest}"
                ),
                response_schema=RoadmapRefinementAI,
                tier="fast",
            )
            by_phase = {m.phase_number: m for m in ai_res.data.milestones}
            for ms in milestones:
                if ms.phase_number in by_phase:
                    if by_phase[ms.phase_number].title.strip():
                        ms.title = by_phase[ms.phase_number].title.strip()[:200]
                    if by_phase[ms.phase_number].objective.strip():
                        ms.objective = by_phase[ms.phase_number].objective.strip()[:500]
            return "hybrid_ai", ai_res.data.schedule_advice.strip()[:400]
        except AppError:
            return "deterministic", ""

    async def create_roadmap(
        self,
        *,
        user_id: uuid.UUID,
        payload: RoadmapCreateRequest,
        gateway: AIGateway | None = None,
    ) -> LearningRoadmap:
        if payload.profile_id is not None:
            prof = await self._profile_repo.get_profile(
                user_id=user_id, profile_id=payload.profile_id
            )
            if prof is None:
                raise NotFoundError("Master profile not found.")

        gap_report: SkillGapReport | None = None
        if payload.skill_gap_report_id is not None:
            gap_report = await self._skills_repo.get_report(
                user_id=user_id, report_id=payload.skill_gap_report_id
            )
            if gap_report is None:
                raise NotFoundError("Skill gap report not found.")

        plan = generate_deterministic_roadmap(
            target_role=payload.target_role,
            learning_mode=payload.learning_mode,
            duration_days=payload.duration_days,
            daily_minutes=payload.daily_minutes,
            weekly_days=payload.weekly_days,
            preferred_format=payload.preferred_format,
            focus_tracks=payload.focus_tracks,
            gap_report=gap_report,
        )

        rm_title = (
            payload.title.strip()
            or f"{payload.duration_days}-Day {payload.target_role} Plan"
        )[:200]

        roadmap = LearningRoadmap(
            user_id=user_id,
            profile_id=payload.profile_id,
            skill_gap_report_id=gap_report.id if gap_report else None,
            title=rm_title,
            target_role=payload.target_role.strip()[:160],
            learning_mode=payload.learning_mode,
            duration_days=payload.duration_days,
            daily_minutes=payload.daily_minutes,
            weekly_days=payload.weekly_days,
            preferred_format=payload.preferred_format,
            budget_preference=payload.budget_preference,
            target_date=payload.target_date,
            placement_deadline=payload.placement_deadline,
            focus_tracks_json=list(payload.focus_tracks),
            schedule_fit_summary=plan.schedule_fit_summary,
            status="active",
            current_version_number=1,
            generation_mode="deterministic",
            generation_context_json=plan.context,
            adaptation_notes_json=[],
        )

        milestones: list[RoadmapMilestone] = []
        for idx, ms in enumerate(plan.milestones):
            m_obj = RoadmapMilestone(
                user_id=user_id,
                phase_number=ms.phase_number,
                week_number=ms.week_number,
                title=ms.title,
                objective=ms.objective,
                prerequisite_skills=ms.prerequisite_skills,
                skills_covered=ms.skills_covered,
                estimated_hours=ms.estimated_hours,
                sort_order=idx,
            )
            milestones.append(m_obj)
            roadmap.milestones.append(m_obj)

        gen_mode, advice = await self._maybe_refine_with_ai(
            user_id=user_id,
            target_role=payload.target_role,
            learning_mode=payload.learning_mode,
            duration_days=payload.duration_days,
            milestones=milestones,
            use_ai=payload.use_ai,
            gateway=gateway,
        )
        roadmap.generation_mode = gen_mode
        if advice:
            roadmap.schedule_fit_summary = f"{roadmap.schedule_fit_summary} AI note: {advice}"

        created = await self._repo.create_roadmap(roadmap)
        await self._session.flush()

        tasks_to_add: list[LearningTask] = []
        for idx, t in enumerate(plan.tasks):
            ms_id = created.milestones[t.milestone_index].id
            tasks_to_add.append(
                LearningTask(
                    roadmap_id=created.id,
                    milestone_id=ms_id,
                    user_id=user_id,
                    task_type=t.task_type,
                    skill_slug=t.skill_slug,
                    title=t.title,
                    description=t.description,
                    scheduled_date=t.scheduled_date,
                    week_number=t.week_number,
                    estimated_minutes=t.estimated_minutes,
                    resources_json=list(t.resources),
                    sort_order=idx,
                )
            )
        self._session.add_all(tasks_to_add)
        await self._session.flush()

        await self._repo.add_version(
            RoadmapVersion(
                roadmap_id=created.id,
                user_id=user_id,
                version_number=1,
                change_reason="Initial personalized roadmap generation",
                snapshot_json={
                    "duration_days": created.duration_days,
                    "daily_minutes": created.daily_minutes,
                    "weekly_days": created.weekly_days,
                    "task_count": len(tasks_to_add),
                    "total_budget_minutes": plan.total_budget_minutes,
                    "assigned_minutes": plan.assigned_minutes,
                },
            )
        )
        await self._repo.log_event(
            LearningProgressEvent(
                user_id=user_id,
                roadmap_id=created.id,
                event_type="roadmap_created",
                minutes_logged=0,
                metadata_json={
                    "duration_days": created.duration_days,
                    "mode": created.learning_mode,
                },
            )
        )
        return await self.get_roadmap(user_id=user_id, roadmap_id=created.id)

    async def update_roadmap(
        self,
        *,
        user_id: uuid.UUID,
        roadmap_id: uuid.UUID,
        payload: RoadmapUpdateRequest,
    ) -> LearningRoadmap:
        rm = await self.get_roadmap(user_id=user_id, roadmap_id=roadmap_id)
        if payload.title is not None:
            rm.title = payload.title.strip()[:200]
        if payload.status is not None:
            rm.status = payload.status
        if payload.daily_minutes is not None:
            rm.daily_minutes = payload.daily_minutes
        if payload.weekly_days is not None:
            rm.weekly_days = payload.weekly_days
        await self._session.flush()
        return await self.get_roadmap(user_id=user_id, roadmap_id=roadmap_id)

    async def regenerate_roadmap(
        self,
        *,
        user_id: uuid.UUID,
        roadmap_id: uuid.UUID,
        payload: RoadmapRegenerateRequest,
        gateway: AIGateway | None = None,
    ) -> LearningRoadmap:
        rm = await self.get_roadmap(user_id=user_id, roadmap_id=roadmap_id)
        if payload.duration_days is not None:
            rm.duration_days = payload.duration_days
        if payload.daily_minutes is not None:
            rm.daily_minutes = payload.daily_minutes
        if payload.weekly_days is not None:
            rm.weekly_days = payload.weekly_days

        gap_id = payload.skill_gap_report_id or rm.skill_gap_report_id
        gap_report: SkillGapReport | None = None
        if gap_id is not None:
            gap_report = await self._skills_repo.get_report(user_id=user_id, report_id=gap_id)

        completed_tasks = [t for t in rm.tasks if t.status == "completed"]
        completed_slugs = {t.skill_slug for t in completed_tasks}

        plan = generate_deterministic_roadmap(
            target_role=rm.target_role,
            learning_mode=rm.learning_mode,
            duration_days=rm.duration_days,
            daily_minutes=rm.daily_minutes,
            weekly_days=rm.weekly_days,
            preferred_format=rm.preferred_format,
            focus_tracks=list(rm.focus_tracks_json or []),
            gap_report=gap_report,
            preserved_completed_slugs=completed_slugs,
        )

        new_milestones = [
            RoadmapMilestone(
                roadmap_id=rm.id,
                user_id=user_id,
                phase_number=ms.phase_number,
                week_number=ms.week_number,
                title=ms.title,
                objective=ms.objective,
                prerequisite_skills=ms.prerequisite_skills,
                skills_covered=ms.skills_covered,
                estimated_hours=ms.estimated_hours,
                sort_order=idx,
            )
            for idx, ms in enumerate(plan.milestones)
        ]

        gen_mode, advice = await self._maybe_refine_with_ai(
            user_id=user_id,
            target_role=rm.target_role,
            learning_mode=rm.learning_mode,
            duration_days=rm.duration_days,
            milestones=new_milestones,
            use_ai=payload.use_ai,
            gateway=gateway,
        )

        await self._repo.replace_future_plan(
            roadmap=rm,
            milestones=new_milestones,
            tasks_to_add=[],
            delete_incomplete_only=True,
        )
        base_sort = max((t.sort_order for t in completed_tasks), default=-1) + 1
        tasks_to_add: list[LearningTask] = []
        for idx, t in enumerate(plan.tasks):
            ms_id = new_milestones[t.milestone_index].id
            tasks_to_add.append(
                LearningTask(
                    roadmap_id=rm.id,
                    milestone_id=ms_id,
                    user_id=user_id,
                    task_type=t.task_type,
                    skill_slug=t.skill_slug,
                    title=t.title,
                    description=t.description,
                    scheduled_date=t.scheduled_date,
                    week_number=t.week_number,
                    estimated_minutes=t.estimated_minutes,
                    resources_json=list(t.resources),
                    sort_order=base_sort + idx,
                )
            )
        self._session.add_all(tasks_to_add)

        rm.current_version_number += 1
        rm.generation_mode = gen_mode
        rm.schedule_fit_summary = (
            f"{plan.schedule_fit_summary} Preserved {len(completed_tasks)} completed task(s)."
        )
        if advice:
            rm.schedule_fit_summary = f"{rm.schedule_fit_summary} AI note: {advice}"
        rm.generation_context_json = plan.context

        await self._repo.add_version(
            RoadmapVersion(
                roadmap_id=rm.id,
                user_id=user_id,
                version_number=rm.current_version_number,
                change_reason=payload.change_reason[:280],
                snapshot_json={
                    "preserved_completed": len(completed_tasks),
                    "new_tasks_scheduled": len(tasks_to_add),
                    "daily_minutes": rm.daily_minutes,
                    "weekly_days": rm.weekly_days,
                },
            )
        )
        await self._repo.log_event(
            LearningProgressEvent(
                user_id=user_id,
                roadmap_id=rm.id,
                event_type="roadmap_regenerated",
                minutes_logged=0,
                metadata_json={"version": rm.current_version_number},
            )
        )
        await self._session.flush()
        return await self.get_roadmap(user_id=user_id, roadmap_id=rm.id)

    async def add_task(
        self,
        *,
        user_id: uuid.UUID,
        roadmap_id: uuid.UUID,
        payload: LearningTaskCreateRequest,
    ) -> LearningTask:
        rm = await self.get_roadmap(user_id=user_id, roadmap_id=roadmap_id)
        ms_id = payload.milestone_id
        if ms_id is not None and not any(m.id == ms_id for m in rm.milestones):
            raise NotFoundError("Roadmap milestone not found.")
        if ms_id is None and rm.milestones:
            ms_id = rm.milestones[0].id
        next_sort = max((t.sort_order for t in rm.tasks), default=-1) + 1
        task = LearningTask(
            roadmap_id=rm.id,
            milestone_id=ms_id,
            user_id=user_id,
            task_type=payload.task_type,
            skill_slug=payload.skill_slug,
            title=payload.title.strip(),
            description=payload.description.strip(),
            scheduled_date=payload.scheduled_date,
            week_number=payload.week_number,
            estimated_minutes=payload.estimated_minutes,
            sort_order=next_sort,
        )
        self._session.add(task)
        await self._session.flush()
        return task

    async def update_task(
        self,
        *,
        user_id: uuid.UUID,
        roadmap_id: uuid.UUID,
        task_id: uuid.UUID,
        payload: LearningTaskUpdateRequest,
    ) -> LearningTask:
        task = await self._repo.get_task(user_id=user_id, roadmap_id=roadmap_id, task_id=task_id)
        if task is None:
            raise NotFoundError("Learning task not found.")

        prev_status = task.status
        if payload.title is not None:
            task.title = payload.title.strip()
        if payload.scheduled_date is not None:
            task.scheduled_date = payload.scheduled_date.strip()
        if payload.sort_order is not None:
            task.sort_order = payload.sort_order
        if payload.study_notes is not None:
            task.study_notes = payload.study_notes.strip()
        if payload.difficulty_feedback is not None:
            task.difficulty_feedback = payload.difficulty_feedback
        if payload.actual_minutes is not None:
            task.actual_minutes = payload.actual_minutes
        if payload.status is not None:
            task.status = payload.status
            if payload.status == "completed":
                task.completed_at = datetime.now(UTC)
                if task.actual_minutes == 0:
                    task.actual_minutes = task.estimated_minutes
            elif prev_status == "completed":
                task.completed_at = None

        await self._repo.log_event(
            LearningProgressEvent(
                user_id=user_id,
                roadmap_id=roadmap_id,
                task_id=task.id,
                event_type=f"task_{task.status}",
                minutes_logged=payload.actual_minutes or 0,
                metadata_json={
                    "skill_slug": task.skill_slug,
                    "difficulty": task.difficulty_feedback,
                },
            )
        )
        await self._session.flush()
        return task

    async def delete_roadmap(self, *, user_id: uuid.UUID, roadmap_id: uuid.UUID) -> None:
        rm = await self.get_roadmap(user_id=user_id, roadmap_id=roadmap_id)
        await self._repo.delete_roadmap(rm)
