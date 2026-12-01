"""Services for Curated Free Learning Resources & AI Project Recommendations (Phase 4E)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.jobs.url_importer import UnsafeURLError, validate_safe_public_url
from app.ai.gateway import AIGateway
from app.ai.schemas import ProjectRecommendationAI
from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.modules.auth.repository import AuthRepository
from app.modules.roadmap.models import (
    LearningProgressEvent,
    LearningResource,
    LearningTask,
    ProjectRecommendation,
    ResourceBookmark,
    RoadmapMilestone,
)
from app.modules.roadmap.projects_engine import build_deterministic_project_spec
from app.modules.roadmap.repository import RoadmapRepository
from app.modules.roadmap.resources_catalog import CURATED_FREE_RESOURCES
from app.modules.roadmap.schemas import (
    LearningResourceOut,
    ProjectGenerateRequest,
    ResourceBookmarkUpdateRequest,
)
from app.modules.skills.repository import SkillsRepository


def _to_resource_out(
    res: LearningResource, bookmark: ResourceBookmark | None
) -> LearningResourceOut:
    return LearningResourceOut(
        id=res.id,
        slug=res.slug,
        title=res.title,
        url=res.url,
        provider_name=res.provider_name,
        category=res.category,
        skill_tags=list(res.skill_tags or []),
        difficulty=res.difficulty,
        estimated_minutes=res.estimated_minutes,
        resource_type=res.resource_type,
        access_model=res.access_model,
        is_indian_student_friendly=res.is_indian_student_friendly,
        source_attribution=res.source_attribution,
        last_verified_date=res.last_verified_date,
        broken_report_count=res.broken_report_count,
        is_verified=res.is_verified,
        bookmarked=bookmark is not None,
        completed=bool(bookmark.is_completed) if bookmark else False,
        user_notes=bookmark.notes if bookmark else "",
    )


class ResourceLibraryService:
    """Curated free-resource discovery, SSRF-checked URL validation, bookmarks & broken reports."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = RoadmapRepository(session)

    async def ensure_seeded(self) -> None:
        existing = await self._repo.list_resources()
        existing_slugs = {r.slug for r in existing}
        added: list[LearningResource] = []
        for spec in CURATED_FREE_RESOURCES:
            if spec.slug in existing_slugs:
                continue
            added.append(
                LearningResource(
                    slug=spec.slug,
                    title=spec.title,
                    url=spec.url,
                    provider_name=spec.provider_name,
                    category=spec.category,
                    skill_tags=list(spec.skill_tags),
                    difficulty=spec.difficulty,
                    estimated_minutes=spec.estimated_minutes,
                    resource_type=spec.resource_type,
                    access_model=spec.access_model,
                    is_indian_student_friendly=spec.is_indian_student_friendly,
                    source_attribution=spec.source_attribution,
                    last_verified_date=spec.last_verified_date,
                    is_verified=True,
                )
            )
        if added:
            self._session.add_all(added)
            await self._session.flush()

    async def list_resources(
        self,
        *,
        user_id: uuid.UUID,
        q: str = "",
        skill: str = "",
        access_model: str = "",
        difficulty: str = "",
        bookmarked_only: bool = False,
    ) -> list[LearningResourceOut]:
        await self.ensure_seeded()
        rows = await self._repo.list_resources()
        bookmarks = await self._repo.list_user_bookmarks(user_id)

        q_low = q.strip().lower()
        sk_low = skill.strip().lower()
        out: list[LearningResourceOut] = []
        for res in rows:
            bm = bookmarks.get(res.id)
            if bookmarked_only and bm is None:
                continue
            if access_model.strip() and res.access_model != access_model.strip():
                continue
            if difficulty.strip() and res.difficulty != difficulty.strip():
                continue
            if sk_low and not any(sk_low in t.lower() for t in res.skill_tags):
                continue
            if q_low:
                tags_str = " ".join(res.skill_tags)
                hay = f"{res.title} {res.provider_name} {res.category} {tags_str}".lower()
                if q_low not in hay:
                    continue
            out.append(_to_resource_out(res, bm))
        return out

    async def validate_resource_url(self, *, url: str) -> dict[str, str]:
        try:
            clean = validate_safe_public_url(url)
        except UnsafeURLError as exc:
            raise AppError(
                status_code=400,
                title="Unsafe Resource URL",
                detail=str(exc),
                error_type="https://careerpilot.ai/errors/unsafe-resource-url",
            ) from exc
        return {"url": clean, "status": "valid_public_url"}

    async def update_bookmark(
        self,
        *,
        user_id: uuid.UUID,
        resource_id: uuid.UUID,
        payload: ResourceBookmarkUpdateRequest,
    ) -> LearningResourceOut:
        res = await self._repo.get_resource(resource_id)
        if res is None:
            raise NotFoundError("Learning resource not found.")
        bm = await self._repo.get_bookmark(user_id=user_id, resource_id=resource_id)

        if not payload.bookmarked:
            if bm is not None:
                await self._session.delete(bm)
                await self._session.flush()
            return _to_resource_out(res, None)

        if bm is None:
            bm = ResourceBookmark(
                user_id=user_id,
                resource_id=resource_id,
                is_completed=payload.is_completed,
                notes=payload.notes.strip(),
            )
            self._session.add(bm)
        else:
            bm.is_completed = payload.is_completed
            bm.notes = payload.notes.strip()
        await self._session.flush()
        return _to_resource_out(res, bm)

    async def report_broken(self, *, resource_id: uuid.UUID) -> LearningResourceOut:
        res = await self._repo.get_resource(resource_id)
        if res is None:
            raise NotFoundError("Learning resource not found.")
        res.broken_report_count += 1
        await self._session.flush()
        return _to_resource_out(res, None)


class ProjectRecommendationService:
    """Original portfolio-building project generator & roadmap milestone importer."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings
        self._repo = RoadmapRepository(session)
        self._skills_repo = SkillsRepository(session)
        self._auth_repo = AuthRepository(session)

    async def list_projects(self, *, user_id: uuid.UUID) -> list[ProjectRecommendation]:
        return await self._repo.list_projects(user_id)

    async def generate_project(
        self,
        *,
        user_id: uuid.UUID,
        payload: ProjectGenerateRequest,
        gateway: AIGateway | None = None,
    ) -> ProjectRecommendation:
        gap_report = None
        if payload.skill_gap_report_id is not None:
            gap_report = await self._skills_repo.get_report(
                user_id=user_id, report_id=payload.skill_gap_report_id
            )
            if gap_report is None:
                raise NotFoundError("Skill gap report not found.")
        if payload.roadmap_id is not None:
            rm = await self._repo.get_roadmap(user_id=user_id, roadmap_id=payload.roadmap_id)
            if rm is None:
                raise NotFoundError("Learning roadmap not found.")

        det = build_deterministic_project_spec(
            target_role=payload.target_role,
            difficulty=payload.difficulty,
            audience_tag=payload.audience_tag,
            available_hours=payload.available_hours,
            gap_report=gap_report,
        )

        title = det.title
        problem = det.problem_statement
        objectives = list(det.learning_objectives)
        core = list(det.core_features)
        advanced = list(det.advanced_features)
        milestones = list(det.milestones)
        testing_req = det.testing_requirements
        deploy_sug = det.deployment_suggestion
        questions = list(det.interview_questions)

        if payload.use_ai:
            consents_list = await self._auth_repo.list_consents(user_id)
            consents = {c.consent_type: c.granted for c in consents_list}
            if bool(consents.get("ai_processing", False)) and gateway is not None:
                try:
                    ai_res = await gateway.generate_structured(
                        session=self._session,
                        user_id=user_id,
                        action="project_recommend",
                        system_prompt=(
                            "Propose an original, realistic portfolio software project targeting "
                            "the candidate's skill gaps & hour budget. NEVER copy commercial labs, "
                            "NEVER mark the project as completed, and NEVER imply already built."
                        ),
                        user_prompt=(
                            f"Target Role: {payload.target_role}\n"
                            f"Difficulty: {payload.difficulty}\nAudience: {payload.audience_tag}\n"
                            f"Target Skills: {det.target_skills}\n"
                            f"Hour Budget: {det.estimated_hours}h"
                        ),
                        response_schema=ProjectRecommendationAI,
                        tier="fast",
                    )
                    title = ai_res.data.title.strip()[:220] or title
                    problem = ai_res.data.problem_statement.strip() or problem
                    if ai_res.data.learning_objectives:
                        objectives = ai_res.data.learning_objectives[:6]
                    if ai_res.data.core_features:
                        core = ai_res.data.core_features[:6]
                    if ai_res.data.advanced_features:
                        advanced = ai_res.data.advanced_features[:4]
                    if ai_res.data.milestones:
                        milestones = ai_res.data.milestones[:6]
                    if ai_res.data.testing_requirements.strip():
                        testing_req = ai_res.data.testing_requirements.strip()
                    if ai_res.data.deployment_suggestion.strip():
                        deploy_sug = ai_res.data.deployment_suggestion.strip()
                    if ai_res.data.interview_questions:
                        questions = ai_res.data.interview_questions[:6]
                except AppError:
                    pass

        rec = ProjectRecommendation(
            user_id=user_id,
            skill_gap_report_id=payload.skill_gap_report_id,
            roadmap_id=payload.roadmap_id,
            title=title,
            difficulty=payload.difficulty,
            audience_tag=payload.audience_tag,
            problem_statement=problem,
            learning_objectives=objectives,
            target_skills=det.target_skills,
            prerequisites=det.prerequisites,
            tech_stack=det.tech_stack,
            core_features=core,
            advanced_features=advanced,
            milestones=milestones,
            testing_requirements=testing_req,
            deployment_suggestion=deploy_sug,
            estimated_hours=det.estimated_hours,
            portfolio_checklist=det.portfolio_checklist,
            readme_structure=det.readme_structure,
            interview_questions=questions,
            added_to_roadmap=False,
        )
        self._session.add(rec)
        await self._session.flush()
        return rec

    async def add_to_roadmap(
        self,
        *,
        user_id: uuid.UUID,
        project_id: uuid.UUID,
        roadmap_id: uuid.UUID,
    ) -> ProjectRecommendation:
        rec = await self._repo.get_project(user_id=user_id, project_id=project_id)
        if rec is None:
            raise NotFoundError("Project recommendation not found.")
        rm = await self._repo.get_roadmap(user_id=user_id, roadmap_id=roadmap_id)
        if rm is None:
            raise NotFoundError("Learning roadmap not found.")

        next_phase = max((m.phase_number for m in rm.milestones), default=0) + 1
        next_week = max((m.week_number for m in rm.milestones), default=1)
        next_ms_sort = max((m.sort_order for m in rm.milestones), default=-1) + 1

        milestone = RoadmapMilestone(
            roadmap_id=rm.id,
            user_id=user_id,
            phase_number=next_phase,
            week_number=next_week,
            title=f"Portfolio Project · {rec.title[:160]}",
            objective=rec.problem_statement[:400],
            prerequisite_skills=list(rec.prerequisites),
            skills_covered=list(rec.target_skills),
            estimated_hours=rec.estimated_hours,
            sort_order=next_ms_sort,
        )
        self._session.add(milestone)
        await self._session.flush()

        base_sort = max((t.sort_order for t in rm.tasks), default=-1) + 1
        today_str = datetime.now(UTC).date().isoformat()
        per_step_mins = max(45, round((rec.estimated_hours * 60) / max(1, len(rec.milestones))))

        tasks: list[LearningTask] = []
        for idx, step_title in enumerate(rec.milestones):
            tasks.append(
                LearningTask(
                    roadmap_id=rm.id,
                    milestone_id=milestone.id,
                    user_id=user_id,
                    task_type="portfolio_project",
                    skill_slug=(rec.target_skills[0].lower() if rec.target_skills else "project"),
                    title=step_title[:240],
                    description=f"Part of project: {rec.title}",
                    scheduled_date=today_str,
                    week_number=next_week,
                    estimated_minutes=min(180, per_step_mins),
                    status="not_started",
                    sort_order=base_sort + idx,
                )
            )
        self._session.add_all(tasks)
        rec.added_to_roadmap = True
        rec.roadmap_id = rm.id
        await self._repo.log_event(
            LearningProgressEvent(
                user_id=user_id,
                roadmap_id=rm.id,
                event_type="project_added_to_roadmap",
                minutes_logged=0,
                metadata_json={"project_id": str(rec.id), "tasks_added": len(tasks)},
            )
        )
        await self._session.flush()
        return rec
