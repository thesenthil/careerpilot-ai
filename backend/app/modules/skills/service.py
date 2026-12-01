"""Service layer for Normalized Skill Taxonomy & Hybrid AI Skill Gap Analyzer."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import EmbeddingService
from app.ai.gateway import AIGateway
from app.ai.schemas import SkillGapInsightsAI
from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.modules.ats.models import ATSReport
from app.modules.auth.repository import AuthRepository
from app.modules.github.models import GitHubRepository
from app.modules.jobs.repository import JobsRepository
from app.modules.profile.models import Profile
from app.modules.profile.repository import ProfileRepository
from app.modules.resume.repository import ResumeBuilderRepository
from app.modules.resume.schemas import ResumeContent
from app.modules.skills.gap_analyzer import compute_hybrid_skill_gaps
from app.modules.skills.models import SkillGapItem, SkillGapReport
from app.modules.skills.repository import SkillsRepository
from app.modules.skills.schemas import (
    SkillGapAnalyzeRequest,
    TaxonomyCatalogOut,
    TaxonomyNodeOut,
)
from app.modules.skills.taxonomy import SKILL_TAXONOMY, TAXONOMY_BY_SLUG


class SkillsService:
    """Orchestrates multi-source hybrid skill gap intelligence and report lifecycle."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings
        self._repo = SkillsRepository(session)
        self._profile_repo = ProfileRepository(session)
        self._resume_repo = ResumeBuilderRepository(session)
        self._jobs_repo = JobsRepository(session)
        self._auth_repo = AuthRepository(session)
        self._embedder = EmbeddingService(settings)

    def get_taxonomy_catalog(self) -> TaxonomyCatalogOut:
        categories = sorted({n.category for n in SKILL_TAXONOMY})
        nodes = [
            TaxonomyNodeOut(
                slug=n.slug,
                canonical_name=n.canonical_name,
                category=n.category,
                aliases=list(n.aliases),
                prerequisites=list(n.prerequisites),
                related_skills=[
                    {
                        "slug": r_slug,
                        "name": TAXONOMY_BY_SLUG[r_slug].canonical_name
                        if r_slug in TAXONOMY_BY_SLUG
                        else r_slug,
                        "reason": reason,
                    }
                    for r_slug, reason in n.related_skills
                ],
                default_hours=n.default_hours,
            )
            for n in SKILL_TAXONOMY
        ]
        return TaxonomyCatalogOut(
            categories=categories,
            role_presets=[
                "Backend Software Engineer",
                "Full-Stack Developer",
                "Frontend Developer",
                "AI / ML Engineer",
                "Campus Placement / Fresher SWE",
                "DevOps / Cloud Engineer",
            ],
            learning_modes=[
                "college_student",
                "fresher",
                "campus_placement",
                "internship",
                "career_transition",
                "working_professional",
            ],
            skills=nodes,
        )

    async def _resolve_profile(
        self, *, user_id: uuid.UUID, profile_id: uuid.UUID | None
    ) -> Profile:
        if profile_id is not None:
            prof = await self._profile_repo.get_profile(user_id=user_id, profile_id=profile_id)
            if prof is None:
                raise NotFoundError("Master profile not found.")
            return prof
        profiles = await self._profile_repo.list_profiles(user_id)
        if not profiles:
            raise NotFoundError("Create a Master Profile before running Skill Gap Analysis.")
        primary = next((p for p in profiles if p.is_default), profiles[0])
        loaded = await self._profile_repo.get_profile(user_id=user_id, profile_id=primary.id)
        if loaded is None:
            raise NotFoundError("Master profile not found.")
        return loaded

    async def list_reports(self, *, user_id: uuid.UUID) -> list[SkillGapReport]:
        return await self._repo.list_reports(user_id)

    async def get_report(self, *, user_id: uuid.UUID, report_id: uuid.UUID) -> SkillGapReport:
        rep = await self._repo.get_report(user_id=user_id, report_id=report_id)
        if rep is None:
            raise NotFoundError("Skill gap report not found.")
        return rep

    async def delete_report(self, *, user_id: uuid.UUID, report_id: uuid.UUID) -> None:
        rep = await self.get_report(user_id=user_id, report_id=report_id)
        await self._repo.delete_report(rep)

    async def analyze_gaps(
        self,
        *,
        user_id: uuid.UUID,
        payload: SkillGapAnalyzeRequest,
        gateway: AIGateway | None = None,
    ) -> SkillGapReport:
        profile = await self._resolve_profile(user_id=user_id, profile_id=payload.profile_id)

        resume_content: ResumeContent | None = None
        if payload.resume_id is not None:
            res = await self._resume_repo.get_resume(user_id=user_id, resume_id=payload.resume_id)
            if res is None:
                raise NotFoundError("Resume not found.")
            resume_content = ResumeContent.model_validate(res.content_json or {})

        jobs = []
        if payload.job_posting_ids:
            jobs = await self._jobs_repo.get_jobs_by_ids(
                user_id=user_id, job_ids=payload.job_posting_ids
            )
            if len(jobs) != len(set(payload.job_posting_ids)):
                raise NotFoundError("One or more selected job postings were not found.")

        gh_repos = list(
            (
                await self._session.scalars(
                    select(GitHubRepository).where(
                        GitHubRepository.user_id == user_id,
                        GitHubRepository.is_private.is_(False),
                    )
                )
            ).all()
        )
        ats_reports = list(
            (
                await self._session.scalars(
                    select(ATSReport)
                    .where(ATSReport.user_id == user_id)
                    .order_by(ATSReport.created_at.desc())
                    .limit(3)
                )
            ).all()
        )

        computed = compute_hybrid_skill_gaps(
            profile=profile,
            resume_content=resume_content,
            github_repos=gh_repos,
            jobs=jobs,
            ats_reports=ats_reports,
            target_role=payload.target_role,
            career_goal_label=payload.career_goal_label,
            learning_mode=payload.learning_mode,
            custom_target_skills=payload.custom_target_skills,
            available_weekly_hours=payload.available_weekly_hours,
            embedder=self._embedder,
        )

        summary_text = computed.summary_text
        next_actions = list(computed.next_actions)
        gen_mode = "deterministic"

        rationale_overrides: dict[str, str] = {}
        if payload.use_ai:
            consents_list = await self._auth_repo.list_consents(user_id)
            consents = {c.consent_type: c.granted for c in consents_list}
            if not bool(consents.get("ai_processing", False)):
                summary_text += (
                    " (AI qualitative narrative skipped: 'ai_processing' consent disabled.)"
                )
            elif gateway is not None:
                gaps_digest = [
                    {
                        "skill": it.skill_name,
                        "importance": it.importance,
                        "status": it.evidence_status,
                        "jd_freq": it.frequency_across_jds,
                        "transferable": it.transferable_from,
                    }
                    for it in computed.items[:14]
                ]
                try:
                    ai_res = await gateway.generate_structured(
                        session=self._session,
                        user_id=user_id,
                        action="skill_gap_insights",
                        system_prompt=(
                            "You are CareerPilot AI Skill Intelligence Advisor. Provide concise, "
                            "encouraging, realistic prioritization guidance strictly based on the "
                            "computed skill evidence states. NEVER claim unverified mastery from "
                            "keywords alone or guarantee hiring readiness."
                        ),
                        user_prompt=(
                            f"Target Role: {payload.target_role}\n"
                            f"Learning Mode: {payload.learning_mode}\n"
                            f"Weekly Hours Budget: {payload.available_weekly_hours}\n"
                            f"Computed Readiness: {computed.readiness_score}/100 "
                            f"(Coverage {computed.coverage_pct}%)\n"
                            f"Analyzed Items: {gaps_digest}"
                        ),
                        response_schema=SkillGapInsightsAI,
                        tier="fast",
                    )
                    gen_mode = "hybrid_ai"
                    summary_text = ai_res.data.executive_summary.strip()
                    if ai_res.data.next_actions:
                        next_actions = ai_res.data.next_actions[:6]
                    for note in ai_res.data.priority_guidance:
                        rationale_overrides[note.skill_name.lower()] = note.recommendation[:350]
                except AppError as exc:
                    summary_text += f" (AI guidance fallback: {exc.detail})"

        report = SkillGapReport(
            user_id=user_id,
            profile_id=profile.id,
            career_goal_label=payload.career_goal_label.strip()[:200],
            target_role=payload.target_role.strip()[:160],
            target_job_ids=[str(j.id) for j in jobs],
            learning_mode=payload.learning_mode,
            readiness_score=computed.readiness_score,
            coverage_pct=computed.coverage_pct,
            scoring_methodology_json=computed.scoring_methodology,
            summary_text=summary_text,
            next_actions_json=next_actions,
            generation_mode=gen_mode,
        )
        for item in computed.items:
            extra_note = rationale_overrides.get(item.skill_name.lower(), "")
            rationale_full = (
                f"{item.rationale} Priority note: {extra_note}" if extra_note else item.rationale
            )
            report.items.append(
                SkillGapItem(
                    user_id=user_id,
                    skill_name=item.skill_name,
                    canonical_slug=item.canonical_slug,
                    category=item.category,
                    importance=item.importance,
                    evidence_status=item.evidence_status,
                    frequency_across_jds=item.frequency_across_jds,
                    estimated_hours=item.estimated_hours,
                    priority_rank=item.priority_rank,
                    prerequisites_json=item.prerequisites,
                    evidence_sources_json=item.evidence_sources,
                    transferable_from_json=item.transferable_from,
                    rationale=rationale_full,
                )
            )
        return await self._repo.create_report(report)
