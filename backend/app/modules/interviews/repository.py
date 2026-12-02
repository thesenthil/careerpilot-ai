"""User-scoped async repository for Phase 6 Interviews (zero IDOR)."""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.interviews.models import (
    EvaluationRubric,
    InterviewerPersona,
    InterviewQuestion,
    InterviewQuestionCategory,
    InterviewQuestionVersion,
)


class InterviewCatalogRepository:
    """Queries curated categories, personas, and user-safe question bank rows."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_categories_with_counts(
        self,
        *,
        user_id: uuid.UUID,
    ) -> list[tuple[InterviewQuestionCategory, int]]:
        cat_stmt = select(InterviewQuestionCategory).order_by(
            InterviewQuestionCategory.sort_order.asc()
        )
        categories = list((await self._session.scalars(cat_stmt)).all())

        count_stmt = (
            select(InterviewQuestion.category_slug, func.count(InterviewQuestion.id))
            .where(
                or_(
                    InterviewQuestion.owner_user_id.is_(None),
                    InterviewQuestion.owner_user_id == user_id,
                )
            )
            .group_by(InterviewQuestion.category_slug)
        )
        counts_map = {
            slug: int(cnt) for slug, cnt in (await self._session.execute(count_stmt)).all()
        }
        return [(cat, counts_map.get(cat.slug, 0)) for cat in categories]

    async def list_personas(self) -> list[InterviewerPersona]:
        stmt = select(InterviewerPersona).order_by(InterviewerPersona.slug.asc())
        return list((await self._session.scalars(stmt)).all())

    async def list_questions(
        self,
        *,
        user_id: uuid.UUID,
        category: str | None = None,
        difficulty: str | None = None,
        experience_level: str | None = None,
        question_type: str | None = None,
        q: str | None = None,
        limit: int = 30,
        offset: int = 0,
    ) -> tuple[list[InterviewQuestion], int]:
        visibility = or_(
            InterviewQuestion.owner_user_id.is_(None),
            InterviewQuestion.owner_user_id == user_id,
        )
        filters = [visibility]
        if category and category.strip():
            filters.append(InterviewQuestion.category_slug == category.strip().lower())
        if difficulty and difficulty.strip():
            filters.append(InterviewQuestion.difficulty == difficulty.strip().lower())
        if experience_level and experience_level.strip():
            filters.append(InterviewQuestion.experience_level == experience_level.strip().lower())
        if question_type and question_type.strip():
            filters.append(InterviewQuestion.question_type == question_type.strip().lower())
        if q and q.strip():
            pattern = f"%{q.strip().lower()}%"
            filters.append(
                or_(
                    func.lower(InterviewQuestion.topic).like(pattern),
                    func.lower(InterviewQuestion.prompt_md).like(pattern),
                    func.lower(InterviewQuestion.slug).like(pattern),
                )
            )

        total = int(
            (
                await self._session.scalar(
                    select(func.count()).select_from(InterviewQuestion).where(*filters)
                )
            )
            or 0
        )
        stmt = (
            select(InterviewQuestion)
            .where(*filters)
            .order_by(InterviewQuestion.category_slug.asc(), InterviewQuestion.slug.asc())
            .limit(limit)
            .offset(offset)
        )
        items = list((await self._session.scalars(stmt)).all())
        return items, total

    async def get_question_for_user(
        self,
        *,
        question_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> InterviewQuestion | None:
        stmt = (
            select(InterviewQuestion)
            .options(selectinload(InterviewQuestion.rubrics))
            .where(
                InterviewQuestion.id == question_id,
                or_(
                    InterviewQuestion.owner_user_id.is_(None),
                    InterviewQuestion.owner_user_id == user_id,
                ),
            )
        )
        return await self._session.scalar(stmt)

    async def create_custom_question(
        self,
        *,
        user_id: uuid.UUID,
        category_slug: str,
        topic: str,
        question_type: str,
        difficulty: str,
        experience_level: str,
        prompt_md: str,
        expected_concepts: list[str],
        common_mistakes: list[str],
        follow_up_prompts: list[str],
        educational_explanation: str,
        example_answer: str,
        is_assessment_only: bool,
    ) -> InterviewQuestion:
        q_row = InterviewQuestion(
            slug=f"custom-{uuid.uuid4().hex[:12]}",
            category_slug=category_slug.strip().lower(),
            topic=topic.strip(),
            question_type=question_type.strip().lower(),
            difficulty=difficulty,
            experience_level=experience_level,
            relevant_roles_json=[],
            prompt_md=prompt_md.strip(),
            expected_concepts_json=expected_concepts,
            common_mistakes_json=common_mistakes,
            follow_up_prompts_json=follow_up_prompts,
            educational_explanation=educational_explanation.strip(),
            example_answer=example_answer.strip(),
            is_assessment_only=is_assessment_only,
            source_label="custom",
            owner_user_id=user_id,
            version_number=1,
        )
        self._session.add(q_row)
        await self._session.flush()
        self._session.add(
            InterviewQuestionVersion(
                question_id=q_row.id,
                version_number=1,
                changelog="User custom question",
                snapshot_json={"topic": q_row.topic, "difficulty": q_row.difficulty},
            )
        )
        self._session.add(
            EvaluationRubric(
                question_id=q_row.id,
                category_slug=q_row.category_slug,
                dimensions_json=["Accuracy", "Concept Coverage", "Clarity"],
                hidden_answer_key_notes="; ".join(expected_concepts),
                is_hidden_during_assessment=True,
            )
        )
        await self._session.flush()
        loaded = await self.get_question_for_user(question_id=q_row.id, user_id=user_id)
        return loaded or q_row
