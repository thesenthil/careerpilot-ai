"""Quality-verification script for Phase 6 Interview Question Bank (>=300 items)."""

from __future__ import annotations

import asyncio
import json
from collections import Counter

from app import main as _app_models  # noqa: F401  -- registers all FK tables in metadata
from app.core.db import async_session_factory
from app.modules.interviews.catalog.categories_personas import CATEGORY_SPECS, PERSONA_SPECS
from app.modules.interviews.catalog.seeder import (
    ALL_CURATED_QUESTIONS,
    ensure_interview_catalog_seeded,
)
from app.modules.interviews.models import (
    EvaluationRubric,
    InterviewerPersona,
    InterviewQuestion,
    InterviewQuestionCategory,
)
from sqlalchemy import func, select


def verify_static_bank() -> dict[str, object]:
    """Validate uniqueness, non-empty pedagogy fields, and category coverage."""
    slugs = [item.slug for item in ALL_CURATED_QUESTIONS]
    dupes = [slug for slug, cnt in Counter(slugs).items() if cnt > 1]
    assert not dupes, f"Duplicate question slugs found: {dupes}"
    assert len(ALL_CURATED_QUESTIONS) >= 300, (
        f"Expected >= 300 questions, got {len(ALL_CURATED_QUESTIONS)}"
    )

    cat_slugs = {c.slug for c in CATEGORY_SPECS}
    counts_by_cat = Counter(item.category_slug for item in ALL_CURATED_QUESTIONS)
    missing_cats = sorted(cat_slugs - set(counts_by_cat.keys()))
    assert not missing_cats, f"Categories missing questions: {missing_cats}"

    unknown_cats = sorted(set(counts_by_cat.keys()) - cat_slugs)
    assert not unknown_cats, f"Questions point to unknown categories: {unknown_cats}"

    for item in ALL_CURATED_QUESTIONS:
        assert len(item.prompt_md.strip()) >= 20, f"Prompt too short: {item.slug}"
        assert len(item.expected_concepts) >= 3, f"Need >=3 concepts: {item.slug}"
        assert len(item.common_mistakes) >= 2, f"Need >=2 mistakes: {item.slug}"
        assert len(item.follow_ups) >= 2, f"Need >=2 follow-ups: {item.slug}"
        assert len(item.educational_explanation.strip()) >= 20, f"Bad explanation: {item.slug}"
        assert len(item.example_answer.strip()) >= 20, f"Bad example: {item.slug}"

    assert len(PERSONA_SPECS) >= 9, f"Expected >= 9 personas, got {len(PERSONA_SPECS)}"
    return {
        "static_categories": len(CATEGORY_SPECS),
        "static_personas": len(PERSONA_SPECS),
        "static_questions": len(ALL_CURATED_QUESTIONS),
        "by_difficulty": dict(Counter(item.difficulty for item in ALL_CURATED_QUESTIONS)),
        "by_type": dict(Counter(item.question_type for item in ALL_CURATED_QUESTIONS)),
    }


async def verify_db_seeding() -> dict[str, int]:
    """Seed Postgres idempotently and verify stored counts."""
    async with async_session_factory() as session:
        await ensure_interview_catalog_seeded(session)
        await session.commit()
        cats = int(
            (await session.scalar(select(func.count()).select_from(InterviewQuestionCategory))) or 0
        )
        personas = int(
            (await session.scalar(select(func.count()).select_from(InterviewerPersona))) or 0
        )
        questions = int(
            (await session.scalar(select(func.count()).select_from(InterviewQuestion))) or 0
        )
        rubrics = int(
            (await session.scalar(select(func.count()).select_from(EvaluationRubric))) or 0
        )
    return {
        "db_categories": cats,
        "db_personas": personas,
        "db_questions": questions,
        "db_rubrics": rubrics,
    }


def main() -> None:
    static_stats = verify_static_bank()
    db_stats = asyncio.run(verify_db_seeding())
    print(json.dumps({**static_stats, **db_stats}, indent=2))


if __name__ == "__main__":
    main()
