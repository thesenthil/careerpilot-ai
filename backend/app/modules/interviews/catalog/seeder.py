"""Idempotent database seeder for 31 Categories, 9 Personas, 310 Curated Questions & Rubrics."""

from __future__ import annotations

import asyncio

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.interviews.catalog.bank_part1_languages_web import PART1_QUESTIONS
from app.modules.interviews.catalog.bank_part2_core_cs_dsa import PART2_QUESTIONS
from app.modules.interviews.catalog.bank_part3_cloud_ai_sec import PART3_QUESTIONS
from app.modules.interviews.catalog.bank_part4_design_hr_campus import PART4_QUESTIONS
from app.modules.interviews.catalog.categories_personas import (
    CATEGORY_SPECS,
    PERSONA_SPECS,
    QuestionSeed,
)
from app.modules.interviews.models import (
    EvaluationRubric,
    InterviewerPersona,
    InterviewQuestion,
    InterviewQuestionCategory,
    InterviewQuestionVersion,
)

ALL_CURATED_QUESTIONS: tuple[QuestionSeed, ...] = (
    *PART1_QUESTIONS,
    *PART2_QUESTIONS,
    *PART3_QUESTIONS,
    *PART4_QUESTIONS,
)

_RUBRIC_DIMENSIONS: dict[str, tuple[str, ...]] = {
    "technical": (
        "Technical Accuracy",
        "Concept Coverage",
        "Edge-Case & Tradeoff Depth",
        "Communication Clarity",
    ),
    "behavioral": (
        "Situation & Context Clarity",
        "Task & Ownership",
        "Concrete Individual Action",
        "Measurable Result & Reflection",
    ),
    "hr": (
        "Role & Career Alignment",
        "Honesty & Self-Awareness",
        "Collaboration & Coachability",
        "Structured Conciseness",
    ),
    "system_design": (
        "Requirements & Constraints",
        "Architecture & Data Model",
        "Scalability & Caching/Async",
        "Reliability & Security Tradeoffs",
    ),
    "communication": (
        "Headline Clarity",
        "Logical Structure",
        "Audience Adaptation",
        "Conciseness",
    ),
    "project_discussion": (
        "Architectural Ownership",
        "Tradeoff & Debugging Depth",
        "Security & Testing Verification",
        "Honest Limitations",
    ),
}
_DEFAULT_DIMS = (
    "Technical Accuracy",
    "Concept Coverage",
    "Structured Clarity",
    "Practical Tradeoffs",
)

_INTERVIEW_SEED_LOCK = asyncio.Lock()


async def ensure_interview_catalog_seeded(session: AsyncSession) -> None:
    """Idempotently seed 31 categories, 9 personas, 310 original questions & hidden rubrics."""
    async with _INTERVIEW_SEED_LOCK:
        await _ensure_interview_catalog_seeded_inner(session)


async def _ensure_interview_catalog_seeded_inner(session: AsyncSession) -> None:
    cat_count = int(
        (await session.scalar(select(func.count()).select_from(InterviewQuestionCategory))) or 0
    )
    if cat_count < len(CATEGORY_SPECS):
        existing_cats = set((await session.scalars(select(InterviewQuestionCategory.slug))).all())
        try:
            async with session.begin_nested():
                for cat in CATEGORY_SPECS:
                    if cat.slug not in existing_cats:
                        session.add(
                            InterviewQuestionCategory(
                                slug=cat.slug,
                                name=cat.name,
                                group_name=cat.group_name,
                                sort_order=cat.sort_order,
                                description=cat.description,
                            )
                        )
                await session.flush()
        except IntegrityError:
            pass

    persona_count = int(
        (await session.scalar(select(func.count()).select_from(InterviewerPersona))) or 0
    )
    if persona_count < len(PERSONA_SPECS):
        existing_personas = set((await session.scalars(select(InterviewerPersona.slug))).all())
        try:
            async with session.begin_nested():
                for p in PERSONA_SPECS:
                    if p.slug not in existing_personas:
                        session.add(
                            InterviewerPersona(
                                slug=p.slug,
                                name=p.name,
                                role_title=p.role_title,
                                default_style=p.default_style,
                                tone_guidance=p.tone_guidance,
                                description=p.description,
                            )
                        )
                await session.flush()
        except IntegrityError:
            pass

    existing_slugs = set(
        (
            await session.scalars(
                select(InterviewQuestion.slug).where(
                    InterviewQuestion.source_label == "original_curated"
                )
            )
        ).all()
    )
    if len(existing_slugs) >= len(ALL_CURATED_QUESTIONS):
        return

    try:
        async with session.begin_nested():
            for spec in ALL_CURATED_QUESTIONS:
                if spec.slug in existing_slugs:
                    continue
                q_row = InterviewQuestion(
                    slug=spec.slug,
                    category_slug=spec.category_slug,
                    topic=spec.topic,
                    question_type=spec.question_type,
                    difficulty=spec.difficulty,
                    experience_level=spec.experience_level,
                    relevant_roles_json=list(spec.relevant_roles),
                    prompt_md=spec.prompt_md,
                    expected_concepts_json=list(spec.expected_concepts),
                    common_mistakes_json=list(spec.common_mistakes),
                    follow_up_prompts_json=list(spec.follow_ups),
                    educational_explanation=spec.educational_explanation,
                    example_answer=spec.example_answer,
                    is_assessment_only=False,
                    source_label="original_curated",
                    owner_user_id=None,
                    version_number=1,
                )
                session.add(q_row)
                await session.flush()

                session.add(
                    InterviewQuestionVersion(
                        question_id=q_row.id,
                        version_number=1,
                        changelog="Curated Phase 6 initial seed",
                        snapshot_json={
                            "slug": spec.slug,
                            "category_slug": spec.category_slug,
                            "difficulty": spec.difficulty,
                            "experience_level": spec.experience_level,
                        },
                    )
                )
                session.add(
                    EvaluationRubric(
                        question_id=q_row.id,
                        category_slug=spec.category_slug,
                        dimensions_json=list(
                            _RUBRIC_DIMENSIONS.get(spec.question_type, _DEFAULT_DIMS)
                        ),
                        hidden_answer_key_notes=(
                            f"Concepts: {'; '.join(spec.expected_concepts)}. "
                            f"Watch for: {'; '.join(spec.common_mistakes)}."
                        ),
                        is_hidden_during_assessment=True,
                    )
                )
            await session.flush()
    except IntegrityError:
        pass
