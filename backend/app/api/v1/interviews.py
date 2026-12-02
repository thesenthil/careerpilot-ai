"""Phase 6 AI Interview Preparation & Voice Interviewer API endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.core.exceptions import NotFoundError
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.interviews.catalog.seeder import ensure_interview_catalog_seeded
from app.modules.interviews.models import InterviewQuestion
from app.modules.interviews.repository import InterviewCatalogRepository
from app.modules.interviews.schemas import (
    CategoryOut,
    CustomQuestionCreateRequest,
    PersonaOut,
    QuestionDetailOut,
    QuestionListOut,
    QuestionSummaryOut,
    RubricOut,
)

router = APIRouter(prefix="/interviews", tags=["interviews"])


def _to_question_summary(row: InterviewQuestion) -> QuestionSummaryOut:
    return QuestionSummaryOut(
        id=row.id,
        slug=row.slug,
        category_slug=row.category_slug,
        topic=row.topic,
        question_type=row.question_type,
        difficulty=row.difficulty,
        experience_level=row.experience_level,
        relevant_roles=list(row.relevant_roles_json or []),
        prompt_md=row.prompt_md,
        source_label=row.source_label,
        is_assessment_only=row.is_assessment_only,
        version_number=row.version_number,
    )


def _to_question_detail(row: InterviewQuestion, *, hide_rubric_keys: bool) -> QuestionDetailOut:
    redacted = bool(hide_rubric_keys or row.is_assessment_only)
    if redacted:
        rubrics_out = [
            RubricOut(
                id=rub.id,
                category_slug=rub.category_slug,
                dimensions=list(rub.dimensions_json or []),
                hidden_answer_key_notes=None,
                is_hidden_during_assessment=True,
            )
            for rub in row.rubrics
        ]
        return QuestionDetailOut(
            id=row.id,
            slug=row.slug,
            category_slug=row.category_slug,
            topic=row.topic,
            question_type=row.question_type,
            difficulty=row.difficulty,
            experience_level=row.experience_level,
            relevant_roles=list(row.relevant_roles_json or []),
            prompt_md=row.prompt_md,
            follow_up_prompts=list(row.follow_up_prompts_json or []),
            expected_concepts=[],
            common_mistakes=[],
            educational_explanation="",
            example_answer="",
            rubrics=rubrics_out,
            rubrics_redacted=True,
            source_label=row.source_label,
            is_assessment_only=row.is_assessment_only,
            version_number=row.version_number,
            created_at=row.created_at,
        )

    rubrics_out = [
        RubricOut(
            id=rub.id,
            category_slug=rub.category_slug,
            dimensions=list(rub.dimensions_json or []),
            hidden_answer_key_notes=rub.hidden_answer_key_notes,
            is_hidden_during_assessment=rub.is_hidden_during_assessment,
        )
        for rub in row.rubrics
    ]
    return QuestionDetailOut(
        id=row.id,
        slug=row.slug,
        category_slug=row.category_slug,
        topic=row.topic,
        question_type=row.question_type,
        difficulty=row.difficulty,
        experience_level=row.experience_level,
        relevant_roles=list(row.relevant_roles_json or []),
        prompt_md=row.prompt_md,
        follow_up_prompts=list(row.follow_up_prompts_json or []),
        expected_concepts=list(row.expected_concepts_json or []),
        common_mistakes=list(row.common_mistakes_json or []),
        educational_explanation=row.educational_explanation,
        example_answer=row.example_answer,
        rubrics=rubrics_out,
        rubrics_redacted=False,
        source_label=row.source_label,
        is_assessment_only=row.is_assessment_only,
        version_number=row.version_number,
        created_at=row.created_at,
    )


@router.get("/categories", response_model=list[CategoryOut])
async def list_interview_categories(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CategoryOut]:
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    rows = await InterviewCatalogRepository(session).list_categories_with_counts(
        user_id=current_user.id
    )
    return [
        CategoryOut(
            id=cat.id,
            slug=cat.slug,
            name=cat.name,
            group_name=cat.group_name,
            sort_order=cat.sort_order,
            description=cat.description,
            question_count=cnt,
        )
        for cat, cnt in rows
    ]


@router.get("/personas", response_model=list[PersonaOut])
async def list_interviewer_personas(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PersonaOut]:
    _ = current_user
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    rows = await InterviewCatalogRepository(session).list_personas()
    return [PersonaOut.model_validate(row) for row in rows]


@router.get("/questions", response_model=QuestionListOut)
async def list_interview_questions(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    category: Annotated[str | None, Query()] = None,
    difficulty: Annotated[str | None, Query()] = None,
    experience_level: Annotated[str | None, Query()] = None,
    question_type: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> QuestionListOut:
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    items, total = await InterviewCatalogRepository(session).list_questions(
        user_id=current_user.id,
        category=category,
        difficulty=difficulty,
        experience_level=experience_level,
        question_type=question_type,
        q=q,
        limit=limit,
        offset=offset,
    )
    return QuestionListOut(
        items=[_to_question_summary(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/questions/{question_id}", response_model=QuestionDetailOut)
async def get_interview_question_detail(
    question_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    hide_rubric_keys: Annotated[bool, Query()] = False,
) -> QuestionDetailOut:
    await ensure_interview_catalog_seeded(session)
    await session.commit()
    row = await InterviewCatalogRepository(session).get_question_for_user(
        question_id=question_id, user_id=current_user.id
    )
    if row is None:
        raise NotFoundError("Interview question not found.")
    return _to_question_detail(row, hide_rubric_keys=hide_rubric_keys)


@router.post(
    "/questions", response_model=QuestionDetailOut, status_code=status.HTTP_201_CREATED
)
async def create_custom_interview_question(
    payload: CustomQuestionCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> QuestionDetailOut:
    await ensure_interview_catalog_seeded(session)
    row = await InterviewCatalogRepository(session).create_custom_question(
        user_id=current_user.id,
        category_slug=payload.category_slug,
        topic=payload.topic,
        question_type=payload.question_type,
        difficulty=payload.difficulty,
        experience_level=payload.experience_level,
        prompt_md=payload.prompt_md,
        expected_concepts=payload.expected_concepts,
        common_mistakes=payload.common_mistakes,
        follow_up_prompts=payload.follow_up_prompts,
        educational_explanation=payload.educational_explanation,
        example_answer=payload.example_answer,
        is_assessment_only=payload.is_assessment_only,
    )
    await session.commit()
    return _to_question_detail(row, hide_rubric_keys=False)
