"""Idempotent database seeder for Coding Topics, Runtimes & 63 Curated Original Problems."""

from __future__ import annotations

import asyncio

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.execution.gateway import DEFAULT_RUNTIME_SPECS
from app.modules.coding.catalog.part1_arrays_strings_hash_sort_search import PART1_PROBLEMS
from app.modules.coding.catalog.part2_pointers_window_prefix_lists_stacks_queues import (
    PART2_PROBLEMS,
)
from app.modules.coding.catalog.part3_recursion_backtracking_trees_bst_heaps import (
    PART3_PROBLEMS,
)
from app.modules.coding.catalog.part4_graphs_greedy_dp_bits_math import PART4_PROBLEMS
from app.modules.coding.catalog.types import TOPIC_SPECS, ProblemSeedSpec, build_starters
from app.modules.coding.models import (
    CodingProblem,
    CodingProblemVersion,
    CodingTopic,
    LanguageRuntime,
    ProblemReferenceSolution,
    ProblemStarterCode,
    ProblemTestCase,
)

ALL_CURATED_PROBLEMS: tuple[ProblemSeedSpec, ...] = (
    *PART1_PROBLEMS,
    *PART2_PROBLEMS,
    *PART3_PROBLEMS,
    *PART4_PROBLEMS,
)


_SEED_LOCK = asyncio.Lock()


async def ensure_coding_catalog_seeded(session: AsyncSession) -> None:
    """Seed topics, runtime registry, and 63 verified problems if absent."""
    async with _SEED_LOCK:
        await _ensure_coding_catalog_seeded_inner(session)


async def _ensure_coding_catalog_seeded_inner(session: AsyncSession) -> None:
    existing_topic_count = int(
        (await session.scalar(select(func.count()).select_from(CodingTopic))) or 0
    )
    if existing_topic_count == 0:
        try:
            async with session.begin_nested():
                for t in TOPIC_SPECS:
                    session.add(
                        CodingTopic(
                            slug=t.slug,
                            name=t.name,
                            category=t.category,
                            sort_order=t.sort_order,
                            description=t.description,
                        )
                    )
                await session.flush()
        except IntegrityError:
            pass

    existing_rt_count = int(
        (await session.scalar(select(func.count()).select_from(LanguageRuntime))) or 0
    )
    if existing_rt_count == 0:
        try:
            async with session.begin_nested():
                for r in DEFAULT_RUNTIME_SPECS:
                    session.add(
                        LanguageRuntime(
                            language=r.language,
                            display_name=r.display_name,
                            monaco_language=r.monaco_language,
                            judge0_language_id=r.judge0_language_id,
                            version_label=r.version_label,
                            is_enabled=True,
                            is_verified=False,
                        )
                    )
                await session.flush()
        except IntegrityError:
            pass

    existing_slugs = set(
        (
            await session.scalars(
                select(CodingProblem.slug).where(CodingProblem.source_type == "curated")
            )
        ).all()
    )
    if len(existing_slugs) >= len(ALL_CURATED_PROBLEMS):
        return

    for spec in ALL_CURATED_PROBLEMS:
        if spec.slug in existing_slugs:
            continue
        examples = [
            {
                "input": tc.input_data,
                "output": tc.expected_output,
                "explanation": tc.explanation or "Matches specification.",
            }
            for tc in spec.test_cases
            if not tc.is_hidden
        ]
        prob = CodingProblem(
            slug=spec.slug,
            title=spec.title,
            difficulty=spec.difficulty,
            primary_topic_slug=spec.primary_topic_slug,
            topic_tags=list(spec.topic_tags),
            statement_md=spec.statement_md,
            input_format_md=spec.input_format_md,
            output_format_md=spec.output_format_md,
            constraints_md=spec.constraints_md,
            examples_json=examples,
            expected_time_complexity=spec.expected_time_complexity,
            expected_space_complexity=spec.expected_space_complexity,
            editorial_md=spec.editorial_md,
            hints_json=list(spec.hints),
            output_compare_mode=spec.output_compare_mode,
            float_tolerance=spec.float_tolerance,
            source_type="curated",
            verification_status="verified",
            is_assessment_eligible=True,
            owner_user_id=None,
            current_version_number=1,
        )
        session.add(prob)
        await session.flush()

        session.add(
            CodingProblemVersion(
                problem_id=prob.id,
                version_number=1,
                changelog="Curated original verified seed",
                snapshot_json={
                    "title": spec.title,
                    "difficulty": spec.difficulty,
                    "topic": spec.primary_topic_slug,
                },
            )
        )

        starters = build_starters(spec.title, spec.input_format_md)
        starters.update(spec.custom_starters)
        for lang, code in starters.items():
            session.add(ProblemStarterCode(problem_id=prob.id, language=lang, starter_code=code))

        for idx, tc in enumerate(spec.test_cases):
            session.add(
                ProblemTestCase(
                    problem_id=prob.id,
                    sort_order=idx,
                    is_hidden=tc.is_hidden,
                    is_edge_case=tc.is_edge_case,
                    input_data=tc.input_data,
                    expected_output=tc.expected_output,
                    explanation=tc.explanation,
                )
            )

        session.add(
            ProblemReferenceSolution(
                problem_id=prob.id,
                language="python",
                source_code=spec.python_solution,
                explanation_md=spec.editorial_md,
                verified_against_tests=True,
            )
        )

    await session.flush()
