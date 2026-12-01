"""Original practical portfolio project recommender grounded in user gaps & hours."""

from __future__ import annotations

from dataclasses import dataclass

from app.modules.skills.models import SkillGapReport
from app.modules.skills.taxonomy import TAXONOMY_BY_SLUG, resolve_role_benchmark


@dataclass(frozen=True)
class DeterministicProjectSpec:
    title: str
    problem_statement: str
    learning_objectives: list[str]
    target_skills: list[str]
    prerequisites: list[str]
    tech_stack: list[str]
    core_features: list[str]
    advanced_features: list[str]
    milestones: list[str]
    testing_requirements: str
    deployment_suggestion: str
    estimated_hours: int
    portfolio_checklist: list[str]
    readme_structure: list[str]
    interview_questions: list[str]


def build_deterministic_project_spec(
    *,
    target_role: str,
    difficulty: str,
    audience_tag: str,
    available_hours: int,
    gap_report: SkillGapReport | None,
) -> DeterministicProjectSpec:
    """Synthesize an original, non-proprietary project scoped cleanly to target skills & hours."""
    gap_skills: list[str] = []
    gap_slugs: list[str] = []
    if gap_report is not None and gap_report.items:
        for it in gap_report.items:
            if it.evidence_status in ("missing", "unknown", "partially_matched"):
                gap_skills.append(it.skill_name)
                gap_slugs.append(it.canonical_slug)
        if not gap_skills:
            gap_skills = [it.skill_name for it in gap_report.items[:4]]
            gap_slugs = [it.canonical_slug for it in gap_report.items[:4]]
    else:
        req, pref = resolve_role_benchmark(target_role)
        for slug in (req + pref)[:4]:
            spec = TAXONOMY_BY_SLUG.get(slug)
            if spec:
                gap_skills.append(spec.canonical_name)
                gap_slugs.append(slug)

    focus_stack = gap_skills[:4] or ["Python", "PostgreSQL", "Docker"]
    prereqs: list[str] = []
    for slug in gap_slugs[:4]:
        spec = TAXONOMY_BY_SLUG.get(slug)
        if spec:
            for p in spec.prerequisites:
                p_name = TAXONOMY_BY_SLUG[p].canonical_name if p in TAXONOMY_BY_SLUG else p
                if p_name not in prereqs:
                    prereqs.append(p_name)

    audience_framing = {
        "placement": "Placement Telemetry & Coding Prep Organizer",
        "final_year": "Campus Capstone Service & Analytics Workspace",
        "open_source": "Developer CLI & Extensible SDK Contribution Starter",
        "resume_worthy": "Production-Grade Service & Audit Dashboard",
    }.get(audience_tag, "Applied Engineering Capstone")

    primary_topic = focus_stack[0] if focus_stack else "Full-Stack"
    title = f"{primary_topic}-Backed {audience_framing} ({difficulty.title()})"[:220]
    scoped_hours = max(6, min(available_hours, 24 if difficulty == "beginner" else available_hours))

    problem = (
        f"Design and ship an original {difficulty}-level system demonstrating "
        f"{', '.join(focus_stack)} tailored for a {target_role} portfolio. "
        "Solve a concrete workflow problem with strict data validation, persistent audit logs, "
        "automated tests, and reproducible setup rather than a generic CRUD tutorial."
    )

    core_features = [
        "Typed schema contracts & clean input validation with clear HTTP error handling.",
        f"Core domain workflow exercising {', '.join(focus_stack[:2])} end to end.",
        "Persistent relational or structured state with ownership/access boundaries.",
        "Seed script + reproducible local startup instructions in README.md.",
    ]
    advanced_features = [
        "Containerized Docker / Compose runtime with health probe endpoint.",
        "GitHub Actions CI workflow running linter, typecheck, and automated test suite.",
    ]
    if difficulty == "advanced":
        advanced_features.append("Rate limiting, telemetry metrics, and benchmark notes in README.")

    q_h = max(2, scoped_hours // 4)
    core_h = max(3, scoped_hours // 3)
    fin_h = max(2, scoped_hours // 6)
    milestones = [
        f"Milestone 1 (Planning & Model): Define schema, API routes & README ({q_h}h).",
        f"Milestone 2 (Core Build): Implement {focus_stack[0]} service cleanly ({core_h}h).",
        f"Milestone 3 (Tests & Docker): Write automated tests & Dockerfile ({q_h}h).",
        f"Milestone 4 (Polish & Walkthrough): Finalize CI, demo notes & QA ({fin_h}h).",
    ]

    return DeterministicProjectSpec(
        title=title,
        problem_statement=problem,
        learning_objectives=[
            f"Apply {sk} inside a cohesive, multi-module codebase." for sk in focus_stack[:3]
        ]
        + ["Write reproducible tests and explain architectural trade-offs confidently."],
        target_skills=focus_stack,
        prerequisites=prereqs or ["Git & GitHub", "Core Programming Basics"],
        tech_stack=focus_stack,
        core_features=core_features,
        advanced_features=advanced_features,
        milestones=milestones,
        testing_requirements=(
            "Include automated unit + API/component tests covering happy paths, invalid inputs, "
            "and boundary cases using PyTest or Vitest."
        ),
        deployment_suggestion=(
            "Package with a Dockerfile and deploy to a free sandbox tier or document reproducible "
            "Docker Compose local launch."
        ),
        estimated_hours=scoped_hours,
        portfolio_checklist=[
            "Original repository with clean commit history and MIT/Apache-2.0 LICENSE.",
            "README with problem statement, architecture overview, setup, and sample output.",
            "Automated tests passing locally and via GitHub Actions CI.",
            ".env.example provided without committing real secrets.",
        ],
        readme_structure=[
            "1. Problem & Architecture Overview",
            "2. Tech Stack & Trade-offs",
            "3. Quickstart & Environment Setup",
            "4. API / Workflow Examples",
            "5. Testing & Verification Results",
        ],
        interview_questions=[
            f"Why did you select {focus_stack[0]} over alternatives in this project?",
            "How did you handle validation errors, edge cases, and test isolation?",
            "What would be your first bottleneck to fix at 10x traffic?",
        ],
    )
