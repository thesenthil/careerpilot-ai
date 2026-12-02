"""31 Interview Question Categories, 9 Respectful Personas, and Authoring Dataclasses."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CategorySpec:
    slug: str
    name: str
    group_name: str
    sort_order: int
    description: str


@dataclass(frozen=True)
class PersonaSpec:
    slug: str
    name: str
    role_title: str
    default_style: str
    tone_guidance: str
    description: str


@dataclass(frozen=True)
class QuestionSeed:
    slug: str
    category_slug: str
    topic: str
    question_type: str
    difficulty: str
    experience_level: str
    relevant_roles: tuple[str, ...]
    prompt_md: str
    expected_concepts: tuple[str, ...]
    common_mistakes: tuple[str, ...]
    follow_ups: tuple[str, ...]
    educational_explanation: str
    example_answer: str


def q(
    slug: str,
    cat: str,
    topic: str,
    qtype: str,
    diff: str,
    lvl: str,
    roles: tuple[str, ...],
    prompt: str,
    concepts: tuple[str, ...],
    mistakes: tuple[str, ...],
    follow_ups: tuple[str, ...],
    explanation: str,
    example: str,
) -> QuestionSeed:
    """Concise builder for original quality-reviewed interview question seeds."""
    return QuestionSeed(
        slug=slug,
        category_slug=cat,
        topic=topic,
        question_type=qtype,
        difficulty=diff,
        experience_level=lvl,
        relevant_roles=roles,
        prompt_md=prompt,
        expected_concepts=concepts,
        common_mistakes=mistakes,
        follow_ups=follow_ups,
        educational_explanation=explanation,
        example_answer=example,
    )


CATEGORY_SPECS: tuple[CategorySpec, ...] = (
    CategorySpec("python", "Python", "languages", 1, "Runtime semantics, typing & concurrency."),
    CategorySpec("java", "Java", "languages", 2, "JVM internals, collections, threads & streams."),
    CategorySpec("javascript", "JavaScript", "languages", 3, "Event loop, closures & prototypes."),
    CategorySpec(
        "typescript", "TypeScript", "languages", 4, "Type narrowing, generics & soundness."
    ),
    CategorySpec("react", "React", "web", 5, "Reconciliation, hooks, state & rendering."),
    CategorySpec("nextjs", "Next.js", "web", 6, "App Router, RSC, caching & SSR patterns."),
    CategorySpec("nodejs", "Node.js", "web", 7, "Libuv event loop, streams & backpressure."),
    CategorySpec("fastapi", "FastAPI", "web", 8, "Async handlers, Pydantic DI & OpenAPI."),
    CategorySpec("sql", "SQL", "data_core", 9, "Joins, window functions, CTEs & indexes."),
    CategorySpec("dbms", "DBMS", "data_core", 10, "ACID, MVCC isolation, B+Trees & WAL."),
    CategorySpec(
        "operating_systems", "Operating Systems", "cs_core", 11, "Scheduling, VM & locks."
    ),
    CategorySpec("computer_networks", "Computer Networks", "cs_core", 12, "TCP/HTTP, DNS & TLS."),
    CategorySpec("oop", "Object-Oriented Design", "cs_core", 13, "SOLID, composition & patterns."),
    CategorySpec(
        "data_structures", "Data Structures", "cs_core", 14, "Trees, heaps, graphs & hashes."
    ),
    CategorySpec("algorithms", "Algorithms", "cs_core", 15, "DP, greedy, graphs & Big-O bounds."),
    CategorySpec(
        "rest_apis", "REST & API Design", "backend", 16, "Idempotency, auth, paging & status."
    ),
    CategorySpec(
        "git_github", "Git & GitHub Workflows", "tooling", 17, "Rebase, bisect & PR review."
    ),
    CategorySpec(
        "docker", "Docker & Containers", "cloud", 18, "Layers, cgroups, multi-stage & net."
    ),
    CategorySpec(
        "cloud_fundamentals", "Cloud Fundamentals", "cloud", 19, "HA, VPC, IAM & scaling."
    ),
    CategorySpec(
        "cybersecurity", "Cybersecurity Core", "security", 20, "Auth, OWASP Top 10 & XSS/IDOR."
    ),
    CategorySpec(
        "ai", "Artificial Intelligence", "ai_data", 21, "Search, agents, planning & eval."
    ),
    CategorySpec("ml", "Machine Learning", "ai_data", 22, "Bias-variance, validation & metrics."),
    CategorySpec("data_science", "Data Science", "ai_data", 23, "A/B tests, leakage & features."),
    CategorySpec("data_analytics", "Data Analytics", "ai_data", 24, "Funnels, cohorts & SQL KPIs."),
    CategorySpec(
        "generative_ai", "Generative AI & RAG", "ai_data", 25, "Chunking, pgvector & guards."
    ),
    CategorySpec(
        "system_design", "System Design", "architecture", 26, "Scalability, caching & queues."
    ),
    CategorySpec("hr", "HR & Career Fit", "people", 27, "Motivation, alignment & offers."),
    CategorySpec(
        "behavioral", "Behavioral (STAR)", "people", 28, "Leadership, conflict & failure."
    ),
    CategorySpec(
        "communication", "Technical Communication", "people", 29, "Clarity & articulation."
    ),
    CategorySpec(
        "project_discussion", "Project Architecture", "people", 30, "Tradeoffs & ownership."
    ),
    CategorySpec(
        "campus_placement", "Campus Placement Mix", "placement", 31, "Fresher CS fundamentals."
    ),
)


PERSONA_SPECS: tuple[PersonaSpec, ...] = (
    PersonaSpec(
        slug="friendly_mentor",
        name="Aarav — Friendly Peer Mentor",
        role_title="Senior Software Engineer & Mentor",
        default_style="supportive",
        tone_guidance=(
            "Encourage reflection, frame follow-ups constructively, highlight partial "
            "strengths before probing missing details."
        ),
        description="Ideal for first-time practice, rebuilding confidence, and guided learning.",
    ),
    PersonaSpec(
        slug="professional_hr",
        name="Meera — Talent & People Partner",
        role_title="Technical Recruiting & HR Lead",
        default_style="formal",
        tone_guidance=(
            "Keep tone courteous, clear, and structured; probe motivation, collaboration, "
            "career alignment, and compensation clarity professionally."
        ),
        description="Focuses on HR screening, role fit, culture alignment, and career goals.",
    ),
    PersonaSpec(
        slug="technical_interviewer",
        name="Vikram — Core Technical Interviewer",
        role_title="Staff Software Engineer",
        default_style="conversational",
        tone_guidance=(
            "Ask concise, precise CS and implementation questions; test conceptual depth "
            "before scaling complexity."
        ),
        description="Balanced CS fundamentals, coding walkthroughs, and API/SQL reasoning.",
    ),
    PersonaSpec(
        slug="senior_swe",
        name="Elena — Principal Code Reviewer",
        role_title="Senior / Principal Software Engineer",
        default_style="challenging",
        tone_guidance=(
            "Focus on edge cases, concurrency hazards, observability, failure modes, and "
            "production tradeoffs with respectful precision."
        ),
        description="Deep production engineering, reliability, debugging, and refactoring drills.",
    ),
    PersonaSpec(
        slug="engineering_manager",
        name="Rohan — Engineering Manager",
        role_title="Engineering Manager",
        default_style="formal",
        tone_guidance=(
            "Focus on STAR ownership, cross-functional conflict resolution, prioritization "
            "under ambiguity, and delivery accountability."
        ),
        description="Managerial, behavioral leadership, scope estimation, and teamwork rounds.",
    ),
    PersonaSpec(
        slug="campus_placement",
        name="Priya — Campus Hiring Panelist",
        role_title="Early-Career University Assessor",
        default_style="supportive",
        tone_guidance=(
            "Target CS basics (OOP, DBMS, OS, Networks), academic projects, and structured "
            "problem thinking tailored for students and freshers."
        ),
        description="Structured for internships, campus drives, and final-year project defense.",
    ),
    PersonaSpec(
        slug="startup_interviewer",
        name="Kabir — Founding Engineer",
        role_title="Lead Product Engineer",
        default_style="concise",
        tone_guidance=(
            "Prioritize pragmatic shipping tradeoffs, full-stack debugging speed, customer "
            "empathy, and iteration under resource constraints."
        ),
        description="High-velocity product startup round focusing on end-to-end execution.",
    ),
    PersonaSpec(
        slug="system_design_interviewer",
        name="Nadia — Distributed Systems Architect",
        role_title="Principal Architecture Reviewer",
        default_style="challenging",
        tone_guidance=(
            "Steer from functional/non-functional requirements into capacity math, data "
            "modeling, caching, queues, and single points of failure."
        ),
        description="Architecture design studio covering scale, consistency, and fault tolerance.",
    ),
    PersonaSpec(
        slug="data_science_interviewer",
        name="Siddharth — Applied ML & Data Lead",
        role_title="Staff Data Scientist",
        default_style="conversational",
        tone_guidance=(
            "Probe data leakage, statistical validity, offline/online metrics, SQL cohorts, "
            "and practical GenAI/RAG grounding."
        ),
        description="Covers ML fundamentals, experimentation, data analytics, and RAG evaluation.",
    ),
)
