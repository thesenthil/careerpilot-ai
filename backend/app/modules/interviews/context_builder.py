"""Grounded user-owned candidate context assembly for Phase 6 InterviewEngine."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.modules.applications.repository import ApplicationsRepository
from app.modules.auth.repository import AuthRepository
from app.modules.github.repository import GitHubRepositoryStore
from app.modules.interviews.models import InterviewMemory
from app.modules.interviews.schemas import GroundedContextOut
from app.modules.jobs.repository import JobsRepository
from app.modules.profile.repository import ProfileRepository
from app.modules.resume.repository import ResumeBuilderRepository
from app.modules.skills.repository import SkillsRepository


class InterviewContextBuilder:
    """Assembles verified, user-approved interview personalization strictly scoped by user_id."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def build_context(
        self,
        *,
        user_id: uuid.UUID,
        profile_id: uuid.UUID | None = None,
        resume_id: uuid.UUID | None = None,
        job_posting_id: uuid.UUID | None = None,
        application_id: uuid.UUID | None = None,
        company_pack_slug: str = "",
        include_github: bool = True,
        include_skill_gaps: bool = True,
        use_interview_memory: bool = False,
        target_role_override: str | None = None,
        experience_level_override: str | None = None,
        overrides: dict[str, Any] | None = None,
    ) -> GroundedContextOut:
        consents = {
            c.consent_type: c.granted
            for c in await AuthRepository(self._session).list_consents(user_id)
        }
        profile_repo = ProfileRepository(self._session)
        profile = None
        if profile_id is not None:
            profile = await profile_repo.get_profile(user_id=user_id, profile_id=profile_id)
            if profile is None:
                raise NotFoundError("Selected profile was not found.")
        else:
            profiles = await profile_repo.list_profiles(user_id)
            if profiles:
                profile = await profile_repo.get_profile(user_id=user_id, profile_id=profiles[0].id)

        citations: list[str] = []
        verified_skills: list[str] = []
        experience_highlights: list[str] = []
        project_highlights: list[str] = []
        target_role = (target_role_override or "").strip()
        exp_level = (experience_level_override or "").strip()

        if profile is not None:
            if not target_role and profile.target_roles:
                target_role = str(profile.target_roles[0])
            if not exp_level and profile.experience_level:
                exp_level = profile.experience_level
            verified_skills = [s.name for s in profile.skills[:18]]
            experience_highlights = [f"{e.role} @ {e.company}" for e in profile.experiences[:4]]
            project_highlights = [
                f"{p.name} ({', '.join((p.tech_stack or [])[:4])})" for p in profile.projects[:4]
            ]
            citations.append(f"profile:{profile.name}")

        resume_highlights: list[str] = []
        resume_repo = ResumeBuilderRepository(self._session)
        resume = None
        if resume_id is not None:
            resume = await resume_repo.get_resume(user_id=user_id, resume_id=resume_id)
            if resume is None:
                raise NotFoundError("Selected resume was not found.")
        else:
            resumes = await resume_repo.list_resumes(user_id)
            if resumes:
                resume = resumes[0]

        if resume is not None:
            content = resume.content_json or {}
            summary = str(content.get("summary") or "").strip()
            if summary:
                resume_highlights.append(summary[:220])
            for exp_item in (content.get("experience") or [])[:3]:
                if isinstance(exp_item, dict):
                    role_name = str(exp_item.get("role") or exp_item.get("title") or "").strip()
                    comp_name = str(exp_item.get("company") or "").strip()
                    if role_name or comp_name:
                        resume_highlights.append(f"{role_name} - {comp_name}".strip(" -"))
            citations.append(f"resume:{resume.title}")

        effective_job_id = job_posting_id
        if application_id is not None:
            app_row = await ApplicationsRepository(self._session).get_application(
                user_id=user_id, application_id=application_id
            )
            if app_row is None:
                raise NotFoundError("Tracked application was not found.")
            citations.append(f"application:{app_row.company_name} ({app_row.role_title})")
            if not target_role and app_row.role_title:
                target_role = app_row.role_title
            if effective_job_id is None and app_row.job_posting_id is not None:
                effective_job_id = app_row.job_posting_id

        job_context_summary = ""
        job_required_skills: list[str] = []
        job_interview_topics: list[str] = []
        if effective_job_id is not None:
            job_row = await JobsRepository(self._session).get_job(
                user_id=user_id, job_id=effective_job_id
            )
            if job_row is None:
                raise NotFoundError("Target job posting was not found.")
            if not target_role and job_row.title:
                target_role = job_row.title
            job_context_summary = f"{job_row.title} at {job_row.company}".strip()
            if job_row.decoding is not None:
                job_required_skills = list((job_row.decoding.required_skills or [])[:12])
                job_interview_topics = list((job_row.decoding.interview_topics or [])[:8])
            citations.append(f"job:{job_row.title}")

        github_repos: list[str] = []
        if include_github:
            conns = await GitHubRepositoryStore(self._session).list_connections(user_id)
            if conns:
                for repo in conns[0].repositories[:4]:
                    lang = repo.primary_language or "multi-lang"
                    github_repos.append(f"{repo.repo_full_name} ({lang}, {repo.stars_count} stars)")
                citations.append(f"github:{conns[0].github_username}")

        skill_gaps: list[str] = []
        if include_skill_gaps:
            reports = await SkillsRepository(self._session).list_reports(user_id)
            if reports:
                skill_gaps = [
                    f"{item.skill_name} ({item.evidence_status})"
                    for item in reports[0].items[:8]
                    if item.evidence_status in ("missing", "weak")
                ]
                citations.append(f"skill_gap:{reports[0].target_role}")

        recalled_memories: list[str] = []
        privacy_notices: list[str] = [
            "Only user-owned verified profile, resume, project, GitHub & job facts are used.",
        ]
        if use_interview_memory:
            if consents.get("interview_memory", False):
                mem_stmt = (
                    select(InterviewMemory)
                    .where(
                        InterviewMemory.user_id == user_id,
                        InterviewMemory.is_active.is_(True),
                    )
                    .order_by(InterviewMemory.updated_at.desc())
                    .limit(6)
                )
                mems = list((await self._session.scalars(mem_stmt)).all())
                recalled_memories = [f"[{m.memory_type}] {m.topic}: {m.insight_text}" for m in mems]
                if recalled_memories:
                    citations.append("interview_memory:user_verified")
            else:
                privacy_notices.append(
                    "Interview Memory is disabled in Privacy Consents and was not queried."
                )

        if company_pack_slug.strip():
            citations.append(f"company_pack:{company_pack_slug.strip().lower()}")

        if not consents.get("ai_processing", False):
            privacy_notices.append(
                "External AI processing consent is OFF; interviews run with curated deterministic "
                "prompts until enabled."
            )

        ctx = GroundedContextOut(
            target_role=target_role or "Software Engineer",
            experience_level=exp_level or "entry",
            verified_skills=verified_skills,
            experience_highlights=experience_highlights,
            project_highlights=project_highlights,
            github_repos=github_repos,
            resume_highlights=resume_highlights,
            job_context_summary=job_context_summary,
            job_required_skills=job_required_skills,
            job_interview_topics=job_interview_topics,
            skill_gaps=skill_gaps,
            recalled_memories=recalled_memories,
            source_citations=citations,
            consent_status=consents,
            privacy_notices=privacy_notices,
        )
        if overrides:
            if isinstance(overrides.get("verified_skills"), list):
                ctx.verified_skills = [str(s)[:80] for s in overrides["verified_skills"][:20]]
            if isinstance(overrides.get("project_highlights"), list):
                ctx.project_highlights = [str(p)[:160] for p in overrides["project_highlights"][:8]]
            if isinstance(overrides.get("skill_gaps"), list):
                ctx.skill_gaps = [str(g)[:100] for g in overrides["skill_gaps"][:10]]
            if isinstance(overrides.get("target_role"), str) and overrides["target_role"].strip():
                ctx.target_role = overrides["target_role"].strip()[:160]
        return ctx
