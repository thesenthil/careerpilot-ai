"""Normalized skill taxonomy, alias normalization, prerequisite DAG, and role benchmarks."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SkillTaxonomySpec:
    """Canonical skill metadata used across ATS, GitHub Evidence, Skill Gap, and Roadmap."""

    slug: str
    canonical_name: str
    category: str
    aliases: tuple[str, ...]
    prerequisites: tuple[str, ...] = ()
    related_skills: tuple[tuple[str, str], ...] = ()
    default_hours: int = 12


SKILL_TAXONOMY: tuple[SkillTaxonomySpec, ...] = (
    # Programming Languages
    SkillTaxonomySpec(
        slug="python",
        canonical_name="Python",
        category="programming_language",
        aliases=("python", "python3", "py"),
        related_skills=(("javascript", "Shared dynamic scripting & general programming logic"),),
        default_hours=18,
    ),
    SkillTaxonomySpec(
        slug="javascript",
        canonical_name="JavaScript",
        category="programming_language",
        aliases=("javascript", "js", "ecmascript"),
        related_skills=(("python", "Shared imperative/async programming foundations"),),
        default_hours=18,
    ),
    SkillTaxonomySpec(
        slug="typescript",
        canonical_name="TypeScript",
        category="programming_language",
        aliases=("typescript", "ts"),
        prerequisites=("javascript",),
        related_skills=(("javascript", "TypeScript adds static types atop JavaScript runtime"),),
        default_hours=12,
    ),
    SkillTaxonomySpec(
        slug="sql",
        canonical_name="SQL",
        category="programming_language",
        aliases=("sql", "t-sql", "pl/sql"),
        related_skills=(("dbms", "Relational set algebra & query foundations"),),
        default_hours=14,
    ),
    SkillTaxonomySpec(
        slug="java",
        canonical_name="Java",
        category="programming_language",
        aliases=("java", "jdk"),
        related_skills=(("cpp", "Strong OOP & static typing parity"),),
        default_hours=24,
    ),
    SkillTaxonomySpec(
        slug="cpp",
        canonical_name="C++",
        category="programming_language",
        aliases=("c++", "cpp"),
        related_skills=(("dsa", "Strong memory/algorithmic complexity grounding"),),
        default_hours=24,
    ),
    SkillTaxonomySpec(
        slug="go",
        canonical_name="Go",
        category="programming_language",
        aliases=("golang", "go lang", "go "),
        prerequisites=("sql",),
        related_skills=(("python", "Server-side typed concurrency transition"),),
        default_hours=16,
    ),
    # Frameworks & Libraries
    SkillTaxonomySpec(
        slug="fastapi",
        canonical_name="FastAPI",
        category="framework",
        aliases=("fastapi",),
        prerequisites=("python", "rest-apis"),
        related_skills=(
            ("django", "Both are Python web frameworks; FastAPI focuses on async/OpenAPI"),
            ("flask", "Shared Python WSGI/ASGI HTTP routing patterns"),
        ),
        default_hours=10,
    ),
    SkillTaxonomySpec(
        slug="django",
        canonical_name="Django",
        category="framework",
        aliases=("django", "django rest framework", "drf"),
        prerequisites=("python", "sql"),
        related_skills=(("fastapi", "Shared Python backend ORM & routing architecture"),),
        default_hours=14,
    ),
    SkillTaxonomySpec(
        slug="flask",
        canonical_name="Flask",
        category="framework",
        aliases=("flask",),
        prerequisites=("python",),
        related_skills=(("fastapi", "Lightweight Python API handler design"),),
        default_hours=8,
    ),
    SkillTaxonomySpec(
        slug="react",
        canonical_name="React",
        category="framework",
        aliases=("react", "reactjs", "react.js"),
        prerequisites=("javascript", "html-css"),
        related_skills=(("typescript", "Component state UI composition"),),
        default_hours=16,
    ),
    SkillTaxonomySpec(
        slug="nextjs",
        canonical_name="Next.js",
        category="framework",
        aliases=("next.js", "nextjs"),
        prerequisites=("react", "typescript"),
        related_skills=(("react", "SSR/App Router extension over React components"),),
        default_hours=12,
    ),
    SkillTaxonomySpec(
        slug="nodejs",
        canonical_name="Node.js",
        category="framework",
        aliases=("node.js", "nodejs", "express", "expressjs", "nestjs"),
        prerequisites=("javascript", "rest-apis"),
        related_skills=(("fastapi", "Async event-loop server API patterns"),),
        default_hours=14,
    ),
    SkillTaxonomySpec(
        slug="tailwind",
        canonical_name="Tailwind CSS",
        category="framework",
        aliases=("tailwind", "tailwindcss"),
        prerequisites=("html-css",),
        default_hours=6,
    ),
    SkillTaxonomySpec(
        slug="html-css",
        canonical_name="HTML & CSS",
        category="framework",
        aliases=("html", "css", "html5", "css3", "responsive design"),
        default_hours=10,
    ),
    SkillTaxonomySpec(
        slug="spring-boot",
        canonical_name="Spring Boot",
        category="framework",
        aliases=("spring boot", "spring framework"),
        prerequisites=("java", "rest-apis"),
        default_hours=20,
    ),
    # Databases & Caching
    SkillTaxonomySpec(
        slug="postgresql",
        canonical_name="PostgreSQL",
        category="database",
        aliases=("postgresql", "postgres", "asyncpg", "pgvector", "psycopg"),
        prerequisites=("sql", "dbms"),
        related_skills=(("mysql", "Both are relational ACID SQL databases; dialects differ"),),
        default_hours=10,
    ),
    SkillTaxonomySpec(
        slug="mysql",
        canonical_name="MySQL",
        category="database",
        aliases=("mysql",),
        prerequisites=("sql", "dbms"),
        related_skills=(("postgresql", "Relational schema design transfers cleanly"),),
        default_hours=8,
    ),
    SkillTaxonomySpec(
        slug="mongodb",
        canonical_name="MongoDB",
        category="database",
        aliases=("mongodb", "mongo", "mongoose"),
        default_hours=10,
    ),
    SkillTaxonomySpec(
        slug="redis",
        canonical_name="Redis",
        category="database",
        aliases=("redis",),
        related_skills=(("postgresql", "Pairs as in-memory cache/rate-limit store beside SQL"),),
        default_hours=6,
    ),
    SkillTaxonomySpec(
        slug="sqlalchemy",
        canonical_name="SQLAlchemy & Migrations",
        category="database",
        aliases=("sqlalchemy", "alembic", "prisma orm", "orm"),
        prerequisites=("python", "sql"),
        default_hours=8,
    ),
    # Developer Tools & Testing
    SkillTaxonomySpec(
        slug="git",
        canonical_name="Git & GitHub",
        category="tool",
        aliases=("git", "github", "version control"),
        default_hours=6,
    ),
    SkillTaxonomySpec(
        slug="pytest",
        canonical_name="PyTest & API Testing",
        category="tool",
        aliases=("pytest", "unittest", "unit testing", "integration testing"),
        prerequisites=("python",),
        related_skills=(("vitest", "Shared test isolation & assertion patterns"),),
        default_hours=8,
    ),
    SkillTaxonomySpec(
        slug="vitest",
        canonical_name="Vitest / Jest & Frontend Testing",
        category="tool",
        aliases=("vitest", "jest", "testing library", "playwright", "cypress"),
        prerequisites=("javascript", "react"),
        related_skills=(("pytest", "Shared mocking & automated test design"),),
        default_hours=8,
    ),
    SkillTaxonomySpec(
        slug="openapi",
        canonical_name="OpenAPI / Swagger",
        category="tool",
        aliases=("openapi", "swagger", "pydantic"),
        prerequisites=("rest-apis",),
        default_hours=4,
    ),
    # Cloud & DevOps
    SkillTaxonomySpec(
        slug="docker",
        canonical_name="Docker & Containers",
        category="cloud",
        aliases=("docker", "dockerfile", "docker-compose", "containers"),
        prerequisites=("linux",),
        related_skills=(("kubernetes", "Docker packaging is prerequisite for orchestration"),),
        default_hours=10,
    ),
    SkillTaxonomySpec(
        slug="kubernetes",
        canonical_name="Kubernetes",
        category="cloud",
        aliases=("kubernetes", "k8s", "helm"),
        prerequisites=("docker", "linux"),
        related_skills=(("docker", "Extends single-host containers into cluster orchestration"),),
        default_hours=18,
    ),
    SkillTaxonomySpec(
        slug="cicd",
        canonical_name="CI/CD Pipelines",
        category="cloud",
        aliases=("ci/cd", "ci / cd", "github actions", "gitlab ci", "jenkins"),
        prerequisites=("git",),
        default_hours=8,
    ),
    SkillTaxonomySpec(
        slug="aws",
        canonical_name="AWS Cloud Foundations",
        category="cloud",
        aliases=("aws", "amazon web services", "ec2", "s3", "lambda", "rds"),
        prerequisites=("linux", "docker"),
        related_skills=(("gcp", "Core IaaS compute/storage concepts map across clouds"),),
        default_hours=18,
    ),
    SkillTaxonomySpec(
        slug="gcp",
        canonical_name="Google Cloud (GCP)",
        category="cloud",
        aliases=("gcp", "google cloud", "cloud run"),
        prerequisites=("linux", "docker"),
        related_skills=(("aws", "Managed container & IAM concepts transfer cleanly"),),
        default_hours=16,
    ),
    SkillTaxonomySpec(
        slug="linux",
        canonical_name="Linux & Shell Scripting",
        category="cloud",
        aliases=("linux", "bash", "shell scripting", "unix"),
        default_hours=10,
    ),
    # Domain Knowledge, Core CS & AI/ML
    SkillTaxonomySpec(
        slug="rest-apis",
        canonical_name="REST API Design",
        category="domain",
        aliases=("rest api", "rest apis", "restful", "http", "graphql"),
        default_hours=8,
    ),
    SkillTaxonomySpec(
        slug="dsa",
        canonical_name="Data Structures & Algorithms",
        category="domain",
        aliases=("dsa", "data structures", "algorithms", "leetcode", "problem solving"),
        default_hours=30,
    ),
    SkillTaxonomySpec(
        slug="dbms",
        canonical_name="DBMS & Indexing",
        category="domain",
        aliases=("dbms", "database management", "normalization", "acid", "indexing"),
        default_hours=12,
    ),
    SkillTaxonomySpec(
        slug="os-cn",
        canonical_name="Operating Systems & Computer Networks",
        category="domain",
        aliases=("operating systems", "computer networks", "os", "tcp/ip", "concurrency"),
        default_hours=14,
    ),
    SkillTaxonomySpec(
        slug="system-design",
        canonical_name="System Design & Scalability",
        category="domain",
        aliases=("system design", "microservices", "distributed systems", "caching"),
        prerequisites=("rest-apis", "postgresql", "redis"),
        default_hours=18,
    ),
    SkillTaxonomySpec(
        slug="machine-learning",
        canonical_name="Machine Learning Foundations",
        category="domain",
        aliases=("machine learning", "scikit-learn", "pytorch", "tensorflow", "ml"),
        prerequisites=("python",),
        default_hours=24,
    ),
    SkillTaxonomySpec(
        slug="llm-rag",
        canonical_name="LLM & RAG Engineering",
        category="domain",
        aliases=(
            "llm",
            "generative ai",
            "rag",
            "gemini",
            "openai",
            "sentence transformers",
            "pgvector",
            "langchain",
        ),
        prerequisites=("python", "rest-apis"),
        default_hours=14,
    ),
    SkillTaxonomySpec(
        slug="aptitude",
        canonical_name="Quantitative & Logical Aptitude",
        category="domain",
        aliases=("aptitude", "quantitative aptitude", "logical reasoning", "placement test"),
        default_hours=12,
    ),
    # Soft Skills & Interview Competencies
    SkillTaxonomySpec(
        slug="communication",
        canonical_name="Technical Communication",
        category="soft_skill",
        aliases=("communication", "documentation", "readme", "collaboration", "teamwork"),
        default_hours=6,
    ),
    SkillTaxonomySpec(
        slug="project-defense",
        canonical_name="Project Explanation & Resume Defense",
        category="interview_competency",
        aliases=("project explanation", "architecture walkthrough", "resume defense"),
        prerequisites=("communication",),
        default_hours=6,
    ),
    SkillTaxonomySpec(
        slug="hr-behavioral",
        canonical_name="HR & Behavioral STAR Interviewing",
        category="interview_competency",
        aliases=("hr interview", "behavioral", "star method", "behavioral interview"),
        prerequisites=("communication",),
        default_hours=6,
    ),
    # Certifications
    SkillTaxonomySpec(
        slug="aws-ccp-cert",
        canonical_name="AWS Cloud Practitioner Concepts",
        category="certification",
        aliases=("aws certified", "cloud practitioner", "solutions architect"),
        prerequisites=("aws",),
        default_hours=16,
    ),
)

TAXONOMY_BY_SLUG: dict[str, SkillTaxonomySpec] = {s.slug: s for s in SKILL_TAXONOMY}
TAXONOMY_BY_NAME: dict[str, SkillTaxonomySpec] = {
    s.canonical_name.lower(): s for s in SKILL_TAXONOMY
}

# Target Role Benchmarks -> (required_slugs, preferred_slugs)
ROLE_BENCHMARKS: dict[str, tuple[list[str], list[str]]] = {
    "backend": (
        ["python", "fastapi", "sql", "postgresql", "rest-apis", "pytest", "git", "docker", "dsa"],
        ["redis", "cicd", "system-design", "aws", "kubernetes"],
    ),
    "fullstack": (
        [
            "typescript",
            "javascript",
            "react",
            "nextjs",
            "python",
            "fastapi",
            "postgresql",
            "rest-apis",
            "git",
        ],
        ["docker", "cicd", "vitest", "tailwind", "redis"],
    ),
    "frontend": (
        ["html-css", "javascript", "typescript", "react", "nextjs", "tailwind", "git", "vitest"],
        ["rest-apis", "cicd", "dsa"],
    ),
    "ai_ml": (
        ["python", "machine-learning", "llm-rag", "sql", "rest-apis", "git", "docker"],
        ["postgresql", "fastapi", "pytest", "aws"],
    ),
    "placement": (
        [
            "dsa",
            "python",
            "sql",
            "dbms",
            "os-cn",
            "aptitude",
            "git",
            "project-defense",
            "hr-behavioral",
        ],
        ["rest-apis", "docker", "communication"],
    ),
    "devops": (
        ["linux", "docker", "kubernetes", "cicd", "aws", "git", "python"],
        ["postgresql", "system-design", "gcp"],
    ),
}


def resolve_role_benchmark(target_role: str) -> tuple[list[str], list[str]]:
    """Map free-text role / student goal to structured required & preferred taxonomy slugs."""
    low = target_role.lower()
    if any(k in low for k in ("placement", "campus", "fresher", "intern", "graduate", "sde-1")):
        return ROLE_BENCHMARKS["placement"]
    if any(k in low for k in ("full stack", "full-stack", "fullstack")):
        return ROLE_BENCHMARKS["fullstack"]
    if any(k in low for k in ("frontend", "front-end", "react", "ui engineer")):
        return ROLE_BENCHMARKS["frontend"]
    if any(k in low for k in ("ai", "ml", "machine learning", "llm", "data scientist")):
        return ROLE_BENCHMARKS["ai_ml"]
    if any(k in low for k in ("devops", "sre", "cloud", "platform")):
        return ROLE_BENCHMARKS["devops"]
    return ROLE_BENCHMARKS["backend"]


def normalize_skill_to_taxonomy(raw_skill: str) -> SkillTaxonomySpec | None:
    """Resolve raw alias/label strictly to canonical taxonomy node (none if unrecognized)."""
    clean = raw_skill.strip().lower()
    if not clean:
        return None
    if clean in TAXONOMY_BY_NAME:
        return TAXONOMY_BY_NAME[clean]
    if clean in TAXONOMY_BY_SLUG:
        return TAXONOMY_BY_SLUG[clean]
    for node in SKILL_TAXONOMY:
        for alias in node.aliases:
            a = alias.strip().lower()
            if len(a) <= 3 or any(ch in a for ch in "+.#/"):
                if re.search(rf"(?<![a-z0-9]){re.escape(a)}(?![a-z0-9])", clean):
                    return node
            elif a in clean or clean == a:
                return node
    return None


def text_matches_taxonomy(corpus_lower: str, node: SkillTaxonomySpec) -> bool:
    """Return True if corpus mentions any canonical alias with safe boundary checks."""
    terms = (node.canonical_name.lower(), *node.aliases)
    for term in terms:
        clean = term.strip().lower()
        if not clean:
            continue
        if len(clean) <= 3 or any(ch in clean for ch in "+.#/ "):
            if re.search(rf"(?<![a-z0-9]){re.escape(clean)}(?![a-z0-9])", corpus_lower):
                return True
        elif clean in corpus_lower:
            return True
    return False
