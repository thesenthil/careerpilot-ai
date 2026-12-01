"""Prerequisite-aware study roadmap scheduler enforcing user time budgets & honest limits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.modules.roadmap.resources_catalog import find_resources_for_skill
from app.modules.skills.models import SkillGapReport
from app.modules.skills.taxonomy import TAXONOMY_BY_SLUG, resolve_role_benchmark


@dataclass(frozen=True)
class PlannedMilestoneSpec:
    phase_number: int
    week_number: int
    title: str
    objective: str
    prerequisite_skills: list[str]
    skills_covered: list[str]
    estimated_hours: int


@dataclass(frozen=True)
class PlannedTaskSpec:
    milestone_index: int
    task_type: str
    skill_slug: str
    title: str
    description: str
    scheduled_date: str
    week_number: int
    estimated_minutes: int
    resources: list[dict[str, str]]


@dataclass(frozen=True)
class PlannedRoadmapResult:
    schedule_fit_summary: str
    total_budget_minutes: int
    assigned_minutes: int
    milestones: list[PlannedMilestoneSpec]
    tasks: list[PlannedTaskSpec]
    deferred_skills: list[str]
    context: dict[str, Any]


def topological_order_skills(
    *, candidate_slugs: list[str], mastered_slugs: set[str]
) -> list[str]:
    """Expand missing prerequisites and emit a dependency-respecting skill order."""
    ordered: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(slug: str) -> None:
        if slug in visited or slug in visiting or slug in mastered_slugs:
            return
        spec = TAXONOMY_BY_SLUG.get(slug)
        if spec is None:
            return
        visiting.add(slug)
        for pre in spec.prerequisites:
            dfs(pre)
        visiting.remove(slug)
        if slug not in visited:
            visited.add(slug)
            ordered.append(slug)

    for s in candidate_slugs:
        dfs(s)
    return ordered


def build_study_session_dates(
    *,
    start_day: date,
    duration_days: int,
    weekly_days: int,
) -> list[tuple[date, int]]:
    """Generate exact study dates respecting weekly_days quota inside duration_days."""
    sessions: list[tuple[date, int]] = []
    cur = start_day
    days_checked = 0
    week_idx = 1
    sessions_this_week = 0

    while days_checked < duration_days:
        if sessions_this_week < weekly_days:
            sessions.append((cur, week_idx))
            sessions_this_week += 1
        cur += timedelta(days=1)
        days_checked += 1
        if days_checked % 7 == 0:
            week_idx += 1
            sessions_this_week = 0
    return sessions


def generate_deterministic_roadmap(
    *,
    target_role: str,
    learning_mode: str,
    duration_days: int,
    daily_minutes: int,
    weekly_days: int,
    preferred_format: str,
    focus_tracks: list[str],
    gap_report: SkillGapReport | None,
    preserved_completed_slugs: set[str] | None = None,
    start_day: date | None = None,
) -> PlannedRoadmapResult:
    """Create a realistic, prerequisite-ordered, time-budgeted roadmap without fabricated claims."""
    today = start_day or datetime.now(UTC).date()
    session_dates = build_study_session_dates(
        start_day=today, duration_days=duration_days, weekly_days=weekly_days
    )
    if not session_dates:
        session_dates = [(today, 1)]

    total_budget_minutes = len(session_dates) * daily_minutes
    completed_slugs = set(preserved_completed_slugs or set())
    mastered_slugs = set(completed_slugs)

    target_slugs: list[str] = []
    if gap_report is not None and gap_report.items:
        for item in gap_report.items:
            if item.evidence_status == "evidence_supported":
                mastered_slugs.add(item.canonical_slug)
            elif item.canonical_slug not in target_slugs:
                target_slugs.append(item.canonical_slug)
    else:
        req, pref = resolve_role_benchmark(target_role)
        target_slugs = list(req) + list(pref)

    # Blend requested placement / student focus tracks cleanly
    track_to_slug: dict[str, list[str]] = {
        "dsa": ["dsa"],
        "aptitude": ["aptitude"],
        "technical_fundamentals": ["dbms", "os-cn"],
        "core_cs": ["dbms", "os-cn"],
        "communication": ["communication"],
        "project_explanation": ["project-defense"],
        "hr_interview": ["hr-behavioral"],
        "portfolio": ["git", "docker"],
    }
    for tr in focus_tracks:
        for slug in track_to_slug.get(tr, []):
            if slug not in target_slugs and slug not in mastered_slugs:
                target_slugs.append(slug)

    if learning_mode in ("campus_placement", "college_student", "fresher", "internship"):
        for slug in ("dsa", "project-defense"):
            if slug not in target_slugs and slug not in mastered_slugs:
                target_slugs.append(slug)

    ordered_skills = topological_order_skills(
        candidate_slugs=target_slugs, mastered_slugs=mastered_slugs
    )
    if not ordered_skills:
        ordered_skills = ["dsa", "system-design", "project-defense"]

    # Budget-aware task synthesis: stop allocating heavy new skills if budget fills up
    task_drafts: list[dict[str, Any]] = []
    allocated_minutes = 0
    included_skills: list[str] = []
    deferred_skills: list[str] = []

    def _can_fit(mins: int) -> bool:
        return allocated_minutes + mins <= total_budget_minutes

    # 1. Core Study + Practice Units per skill in prerequisite order
    for slug in ordered_skills:
        spec = TAXONOMY_BY_SLUG.get(slug)
        if spec is None:
            continue
        resources = find_resources_for_skill(slug, limit=2)
        study_block = min(daily_minutes, max(30, min(90, daily_minutes)))
        practice_block = min(daily_minutes, 60 if daily_minutes >= 60 else daily_minutes)

        needed = study_block + (practice_block if preferred_format != "reading" else 0)
        if not _can_fit(study_block):
            deferred_skills.append(spec.canonical_name)
            continue

        included_skills.append(slug)
        allocated_minutes += study_block
        task_drafts.append(
            {
                "phase": 1 if not spec.prerequisites else 2,
                "task_type": "study",
                "skill_slug": slug,
                "title": f"Study {spec.canonical_name} Core Concepts",
                "description": (
                    f"Learn foundational {spec.canonical_name} concepts "
                    f"({spec.category.replace('_', ' ')})."
                ),
                "estimated_minutes": study_block,
                "resources": resources,
            }
        )

        if preferred_format != "reading" and _can_fit(needed - study_block):
            allocated_minutes += practice_block
            task_drafts.append(
                {
                    "phase": 1 if not spec.prerequisites else 2,
                    "task_type": "practice",
                    "skill_slug": slug,
                    "title": f"Hands-On Practice: {spec.canonical_name}",
                    "description": (
                        f"Solve guided labs or build a sample with {spec.canonical_name}."
                    ),
                    "estimated_minutes": practice_block,
                    "resources": resources,
                }
            )

    # 2. Mini-project / Portfolio milestone if budget permits
    proj_mins = min(daily_minutes, 90)
    if _can_fit(proj_mins) and included_skills:
        allocated_minutes += proj_mins
        lead_skills = ", ".join(
            TAXONOMY_BY_SLUG[s].canonical_name for s in included_skills[:3] if s in TAXONOMY_BY_SLUG
        )
        task_drafts.append(
            {
                "phase": 3,
                "task_type": "mini_project",
                "skill_slug": included_skills[0],
                "title": f"Applied Mini-Project ({lead_skills})",
                "description": (
                    "Build and test a scoped mini-project integrating your priority target skills."
                ),
                "estimated_minutes": proj_mins,
                "resources": find_resources_for_skill(included_skills[0], limit=1),
            }
        )

    # 3. Revision & Interview Prep / Assessment blocks
    rev_mins = min(daily_minutes, 45)
    if _can_fit(rev_mins) and included_skills:
        allocated_minutes += rev_mins
        task_drafts.append(
            {
                "phase": 4,
                "task_type": "revision",
                "skill_slug": included_skills[0],
                "title": "Active Recall & Notes Revision Session",
                "description": "Review key notes, edge cases, and flashcards from Modules 1–3.",
                "estimated_minutes": rev_mins,
                "resources": [],
            }
        )

    prep_mins = min(daily_minutes, 60)
    if _can_fit(prep_mins):
        allocated_minutes += prep_mins
        task_drafts.append(
            {
                "phase": 4,
                "task_type": "interview_prep",
                "skill_slug": "project-defense",
                "title": f"Interview Explanation Drill ({target_role})",
                "description": (
                    "Practice explaining architecture trade-offs and STAR stories aloud."
                ),
                "estimated_minutes": prep_mins,
                "resources": [],
            }
        )

    # Assign concrete dates within session_dates slots and create milestones per Phase
    milestones_specs: list[PlannedMilestoneSpec] = []
    phase_map: dict[int, list[dict[str, Any]]] = {1: [], 2: [], 3: [], 4: []}
    for td in task_drafts:
        phase_map[int(td["phase"])].append(td)

    phase_defs = [
        (
            1,
            "Phase 1 · Foundations & Prerequisites",
            "Close foundational prerequisites before frameworks.",
        ),
        (
            2,
            "Phase 2 · Core Role Stack & Hands-On Practice",
            "Build role-specific technical workflows.",
        ),
        (
            3,
            "Phase 3 · Applied Mini-Project & Portfolio Proof",
            "Convert studied topics into tested code artifacts.",
        ),
        (
            4,
            "Phase 4 · Revision & Interview Readiness",
            "Consolidate concepts and practice explanations.",
        ),
    ]

    milestone_idx_by_phase: dict[int, int] = {}
    planned_tasks: list[PlannedTaskSpec] = []
    slot_idx = 0

    for phase_num, phase_title, phase_obj in phase_defs:
        p_tasks = phase_map[phase_num]
        if not p_tasks:
            continue
        first_slot = min(slot_idx, len(session_dates) - 1)
        week_num = session_dates[first_slot][1]
        skills_cov: list[str] = []
        prereqs: list[str] = []
        total_p_mins = 0
        for td in p_tasks:
            sk = str(td["skill_slug"])
            if sk not in skills_cov:
                skills_cov.append(sk)
            spec = TAXONOMY_BY_SLUG.get(sk)
            if spec:
                for p in spec.prerequisites:
                    if p not in prereqs:
                        prereqs.append(p)
            total_p_mins += int(td["estimated_minutes"])

        m_idx = len(milestones_specs)
        milestone_idx_by_phase[phase_num] = m_idx
        milestones_specs.append(
            PlannedMilestoneSpec(
                phase_number=phase_num,
                week_number=week_num,
                title=phase_title,
                objective=phase_obj,
                prerequisite_skills=prereqs,
                skills_covered=skills_cov,
                estimated_hours=max(1, round(total_p_mins / 60)),
            )
        )

        for td in p_tasks:
            s_date, s_week = session_dates[min(slot_idx, len(session_dates) - 1)]
            slot_idx += 1
            planned_tasks.append(
                PlannedTaskSpec(
                    milestone_index=m_idx,
                    task_type=str(td["task_type"]),
                    skill_slug=str(td["skill_slug"]),
                    title=str(td["title"])[:240],
                    description=str(td["description"]),
                    scheduled_date=s_date.isoformat(),
                    week_number=s_week,
                    estimated_minutes=int(td["estimated_minutes"]),
                    resources=list(td["resources"]),
                )
            )

    defer_list = ", ".join(deferred_skills[:5])
    defer_note = (
        f" Deferred lower-priority stretch topics to fit budget: {defer_list}."
        if deferred_skills
        else " All targeted gaps fit inside your stated availability."
    )
    schedule_fit_summary = (
        f"Scheduled {len(planned_tasks)} task(s) ({round(allocated_minutes / 60, 1)}h planned <= "
        f"{round(total_budget_minutes / 60, 1)}h available across {duration_days} days at "
        f"{daily_minutes}m x {weekly_days}d/wk).{defer_note} "
        "Self-paced completion tracks study effort only and never guarantees hiring readiness."
    )

    return PlannedRoadmapResult(
        schedule_fit_summary=schedule_fit_summary,
        total_budget_minutes=total_budget_minutes,
        assigned_minutes=allocated_minutes,
        milestones=milestones_specs,
        tasks=planned_tasks,
        deferred_skills=deferred_skills,
        context={
            "ordered_skills": included_skills,
            "deferred_skills": deferred_skills,
            "session_count": len(session_dates),
            "preserved_completed_count": len(completed_slugs),
        },
    )
