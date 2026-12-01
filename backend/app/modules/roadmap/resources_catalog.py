"""Curated seed catalog of verified, legitimately free learning resources."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SeedResourceSpec:
    slug: str
    title: str
    url: str
    provider_name: str
    category: str
    skill_tags: tuple[str, ...]
    difficulty: str
    estimated_minutes: int
    resource_type: str
    access_model: str  # "fully_free" | "free_audit_paid_cert" | "free_trial" | "paid"
    is_indian_student_friendly: bool
    source_attribution: str
    last_verified_date: str = "2026-12-02"


CURATED_FREE_RESOURCES: tuple[SeedResourceSpec, ...] = (
    SeedResourceSpec(
        slug="python-official-tutorial",
        title="The Official Python 3 Tutorial",
        url="https://docs.python.org/3/tutorial/index.html",
        provider_name="Python Software Foundation",
        category="programming_language",
        skill_tags=("python",),
        difficulty="beginner",
        estimated_minutes=240,
        resource_type="documentation",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="Official Python Documentation (PSF)",
    ),
    SeedResourceSpec(
        slug="fastapi-official-tutorial",
        title="FastAPI Official User Guide & Tutorial",
        url="https://fastapi.tiangolo.com/tutorial/",
        provider_name="FastAPI Docs",
        category="framework",
        skill_tags=("fastapi", "python", "rest-apis", "openapi"),
        difficulty="intermediate",
        estimated_minutes=180,
        resource_type="documentation",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="Official FastAPI Documentation",
    ),
    SeedResourceSpec(
        slug="postgresql-official-tutorial",
        title="PostgreSQL Official SQL & Indexing Tutorial",
        url="https://www.postgresql.org/docs/current/tutorial.html",
        provider_name="PostgreSQL Global Development Group",
        category="database",
        skill_tags=("postgresql", "sql", "dbms"),
        difficulty="beginner",
        estimated_minutes=180,
        resource_type="documentation",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="Official PostgreSQL Documentation",
    ),
    SeedResourceSpec(
        slug="mdn-web-docs-js",
        title="MDN Web Docs — JavaScript & Web Platform Guide",
        url="https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide",
        provider_name="MDN Web Docs",
        category="programming_language",
        skill_tags=("javascript", "html-css", "rest-apis"),
        difficulty="beginner",
        estimated_minutes=240,
        resource_type="documentation",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="MDN Web Docs (Mozilla)",
    ),
    SeedResourceSpec(
        slug="react-official-learn",
        title="React Official Interactive Tutorial (Learn React)",
        url="https://react.dev/learn",
        provider_name="React Docs",
        category="framework",
        skill_tags=("react", "javascript", "typescript"),
        difficulty="beginner",
        estimated_minutes=210,
        resource_type="interactive_guide",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="Official React Documentation",
    ),
    SeedResourceSpec(
        slug="nextjs-official-learn",
        title="Next.js App Router Foundations Course",
        url="https://nextjs.org/learn",
        provider_name="Next.js Docs",
        category="framework",
        skill_tags=("nextjs", "react", "typescript", "tailwind"),
        difficulty="intermediate",
        estimated_minutes=240,
        resource_type="interactive_course",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="Official Next.js Learning Path",
    ),
    SeedResourceSpec(
        slug="freecodecamp-curriculum",
        title="freeCodeCamp Open Curriculum (JS, Python, APIs & Testing)",
        url="https://www.freecodecamp.org/learn/",
        provider_name="freeCodeCamp",
        category="fullstack",
        skill_tags=("javascript", "python", "html-css", "sql", "rest-apis"),
        difficulty="beginner",
        estimated_minutes=300,
        resource_type="interactive_curriculum",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="freeCodeCamp.org Open Source Curriculum",
    ),
    SeedResourceSpec(
        slug="the-odin-project-fullstack",
        title="The Odin Project — Foundations & Full-Stack Path",
        url="https://www.theodinproject.com/paths",
        provider_name="The Odin Project",
        category="fullstack",
        skill_tags=("html-css", "javascript", "nodejs", "react", "git"),
        difficulty="beginner",
        estimated_minutes=300,
        resource_type="project_curriculum",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="The Odin Project Open Curriculum",
    ),
    SeedResourceSpec(
        slug="cs50-harvard-open",
        title="CS50x Introduction to Computer Science",
        url="https://cs50.harvard.edu/x/",
        provider_name="Harvard CS50",
        category="core_cs",
        skill_tags=("dsa", "python", "sql", "os-cn"),
        difficulty="beginner",
        estimated_minutes=360,
        resource_type="lecture_course",
        access_model="free_audit_paid_cert",
        is_indian_student_friendly=True,
        source_attribution="Harvard CS50 OpenCourseWare (Free Audit)",
    ),
    SeedResourceSpec(
        slug="roadmap-sh-developer-paths",
        title="roadmap.sh Interactive Developer & Backend Roadmaps",
        url="https://roadmap.sh/backend",
        provider_name="roadmap.sh",
        category="architecture",
        skill_tags=("rest-apis", "docker", "kubernetes", "cicd", "system-design"),
        difficulty="intermediate",
        estimated_minutes=120,
        resource_type="reference_map",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="roadmap.sh Community Roadmaps",
    ),
    SeedResourceSpec(
        slug="github-skills-interactive",
        title="GitHub Skills Interactive Git & Actions Labs",
        url="https://skills.github.com/",
        provider_name="GitHub Skills",
        category="tool",
        skill_tags=("git", "cicd", "communication"),
        difficulty="beginner",
        estimated_minutes=90,
        resource_type="interactive_lab",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="GitHub Skills Official Labs",
    ),
    SeedResourceSpec(
        slug="microsoft-learn-docker-cloud",
        title="Microsoft Learn — Containers, Kubernetes & Cloud Engineering",
        url="https://learn.microsoft.com/en-us/training/",
        provider_name="Microsoft Learn",
        category="cloud",
        skill_tags=("docker", "kubernetes", "cicd", "linux"),
        difficulty="intermediate",
        estimated_minutes=180,
        resource_type="guided_module",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="Microsoft Learn Free Documentation & Sandbox",
    ),
    SeedResourceSpec(
        slug="google-developers-ml-crash",
        title="Google Developers Machine Learning Crash Course",
        url="https://developers.google.com/machine-learning/crash-course",
        provider_name="Google Developers",
        category="ai_ml",
        skill_tags=("machine-learning", "llm-rag", "python"),
        difficulty="intermediate",
        estimated_minutes=240,
        resource_type="interactive_course",
        access_model="fully_free",
        is_indian_student_friendly=True,
        source_attribution="Google Developers Learning",
    ),
    SeedResourceSpec(
        slug="nptel-swayam-dsa-cs",
        title="NPTEL / SWAYAM — DSA, DBMS, OS & Placement Prep (IITs)",
        url="https://nptel.ac.in/courses",
        provider_name="NPTEL / SWAYAM",
        category="placement",
        skill_tags=("dsa", "dbms", "os-cn", "python", "aptitude"),
        difficulty="beginner",
        estimated_minutes=300,
        resource_type="university_lectures",
        access_model="free_audit_paid_cert",
        is_indian_student_friendly=True,
        source_attribution="NPTEL IIT Lectures via SWAYAM (Free Audits; Optional Exam Fee)",
    ),
)


def find_resources_for_skill(skill_slug: str, *, limit: int = 2) -> list[dict[str, str]]:
    """Match curated free resources by canonical skill tag for attachment onto roadmap tasks."""
    matches = [r for r in CURATED_FREE_RESOURCES if skill_slug in r.skill_tags]
    if not matches:
        matches = [r for r in CURATED_FREE_RESOURCES if r.slug in ("roadmap-sh-developer-paths",)]
    return [
        {
            "slug": r.slug,
            "title": r.title,
            "url": r.url,
            "provider_name": r.provider_name,
            "access_model": r.access_model,
        }
        for r in matches[:limit]
    ]
