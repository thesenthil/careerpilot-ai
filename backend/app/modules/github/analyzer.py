"""Deterministic repository stack, architecture, testing, CI/CD, and security analyzer."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from app.adapters.github.client import GitHubRepoSnapshot

# Dependency keyword -> (category_key, canonical_label)
_DEPENDENCY_SIGNATURES: dict[str, tuple[str, str]] = {
    "fastapi": ("frameworks", "FastAPI"),
    "django": ("frameworks", "Django"),
    "flask": ("frameworks", "Flask"),
    "sqlalchemy": ("databases", "SQLAlchemy"),
    "alembic": ("databases", "Alembic"),
    "asyncpg": ("databases", "PostgreSQL"),
    "psycopg": ("databases", "PostgreSQL"),
    "pgvector": ("databases", "PostgreSQL"),
    "pymysql": ("databases", "MySQL"),
    "pymongo": ("databases", "MongoDB"),
    "mongoose": ("databases", "MongoDB"),
    "prisma": ("databases", "Prisma ORM"),
    "redis": ("databases", "Redis"),
    "pydantic": ("backend", "Pydantic"),
    "uvicorn": ("backend", "Uvicorn"),
    "express": ("backend", "Express.js"),
    "nestjs": ("backend", "NestJS"),
    "@nestjs/core": ("backend", "NestJS"),
    "next": ("frontend", "Next.js"),
    "react": ("frontend", "React"),
    "tailwindcss": ("frontend", "Tailwind CSS"),
    "vue": ("frontend", "Vue.js"),
    "svelte": ("frontend", "Svelte"),
    "typescript": ("languages", "TypeScript"),
    "torch": ("ai_ml", "PyTorch"),
    "pytorch": ("ai_ml", "PyTorch"),
    "tensorflow": ("ai_ml", "TensorFlow"),
    "scikit-learn": ("ai_ml", "scikit-learn"),
    "sentence-transformers": ("ai_ml", "Sentence Transformers"),
    "google-genai": ("ai_ml", "Gemini SDK"),
    "openai": ("ai_ml", "OpenAI SDK"),
    "langchain": ("ai_ml", "LangChain"),
    "transformers": ("ai_ml", "HuggingFace Transformers"),
    "pytest": ("testing", "PyTest"),
    "vitest": ("testing", "Vitest"),
    "jest": ("testing", "Jest"),
    "playwright": ("testing", "Playwright"),
    "cypress": ("testing", "Cypress"),
    "httpx": ("apis", "HTTP Client / REST"),
    "graphql": ("apis", "GraphQL"),
    "strawberry-graphql": ("apis", "GraphQL"),
    "ruff": ("devops", "Ruff Linter"),
    "mypy": ("devops", "Mypy Type Checking"),
    "eslint": ("devops", "ESLint"),
    "docker": ("devops", "Docker"),
}

_DEPLOY_URL_RE = re.compile(r"https?://[^\s)>\"']+")


@dataclass(frozen=True)
class RepoIntelligenceResult:
    """Extracted stack, architecture, documentation, security hygiene & evidence citations."""

    readme_excerpt: str
    inspected_files_meta: list[dict[str, Any]]
    detected_stack: dict[str, list[str]]
    architecture_notes: list[str]
    security_hygiene: list[str]
    documentation_summary: dict[str, Any]
    evidence_items: list[dict[str, Any]]


def _add_stack(stack: dict[str, list[str]], category: str, item: str) -> None:
    bucket = stack.setdefault(category, [])
    if item not in bucket:
        bucket.append(item)


def _add_evidence(
    items: list[dict[str, Any]],
    *,
    claim: str,
    category: str,
    confidence_tier: str,
    file_path: str,
    source_url: str,
    snippet: str,
) -> None:
    if any(x["claim"] == claim and x["file_path"] == file_path for x in items):
        return
    items.append(
        {
            "claim": claim,
            "category": category,
            "confidence_tier": confidence_tier,
            "file_path": file_path,
            "source_url": source_url,
            "snippet": snippet[:180],
        }
    )


def analyze_repository_snapshot(repo: GitHubRepoSnapshot) -> RepoIntelligenceResult:
    """Analyze bounded metadata & inspected files deterministically with evidence citations."""
    stack: dict[str, list[str]] = {
        "languages": [],
        "frameworks": [],
        "databases": [],
        "apis": [],
        "frontend": [],
        "backend": [],
        "ai_ml": [],
        "devops": [],
        "testing": [],
    }
    evidence: list[dict[str, Any]] = []
    arch_notes: list[str] = []
    sec_notes: list[str] = []

    # 1. Languages from GitHub /languages endpoint
    if repo.primary_language:
        _add_stack(stack, "languages", repo.primary_language)
    for lang in repo.languages:
        _add_stack(stack, "languages", lang)
    if repo.languages:
        top_langs = ", ".join(list(repo.languages.keys())[:4])
        _add_evidence(
            evidence,
            claim=f"Repository language breakdown: {top_langs}",
            category="languages",
            confidence_tier="verified_repository",
            file_path="(GitHub /languages metadata)",
            source_url=repo.html_url,
            snippet=top_langs,
        )

    # 2. Parse inspected manifest, README, Dockerfile, and workflow files
    readme_text = ""
    readme_url = repo.html_url
    readme_path = "README.md"
    inspected_meta: list[dict[str, Any]] = []

    for f in repo.inspected_files:
        inspected_meta.append(
            {
                "path": f.path,
                "size_bytes": f.size_bytes,
                "html_url": f.html_url,
                "injection_flagged": f.injection_flagged,
            }
        )
        low_path = f.path.lower()
        low_content = f.content.lower()

        if low_path.split("/")[-1].startswith("readme"):
            if len(f.content) > len(readme_text):
                readme_text = f.content
                readme_url = f.html_url
                readme_path = f.path

        if low_path.endswith("package.json"):
            try:
                pkg = json.loads(f.content)
                if isinstance(pkg, dict):
                    deps: dict[str, Any] = {}
                    for sec in ("dependencies", "devDependencies"):
                        part = pkg.get(sec)
                        if isinstance(part, dict):
                            deps.update(part)
                    for dep_name in deps:
                        key = dep_name.lower()
                        if key in _DEPENDENCY_SIGNATURES:
                            cat, label = _DEPENDENCY_SIGNATURES[key]
                            _add_stack(stack, cat, label)
                            _add_evidence(
                                evidence,
                                claim=f"Uses {label}",
                                category=cat,
                                confidence_tier="verified_repository",
                                file_path=f.path,
                                source_url=f.html_url,
                                snippet=f"{dep_name}: {deps[dep_name]}",
                            )
                    scripts = pkg.get("scripts")
                    if isinstance(scripts, dict) and any(
                        k in scripts for k in ("test", "lint", "build")
                    ):
                        _add_evidence(
                            evidence,
                            claim="Configured npm automation scripts (test/lint/build)",
                            category="devops",
                            confidence_tier="verified_repository",
                            file_path=f.path,
                            source_url=f.html_url,
                            snippet=", ".join(list(scripts.keys())[:6]),
                        )
            except ValueError:
                pass

        elif low_path.endswith(("requirements.txt", "pyproject.toml")):
            for sig, (cat, label) in _DEPENDENCY_SIGNATURES.items():
                if re.search(rf"(?<![a-z0-9_-]){re.escape(sig)}(?![a-z0-9_-])", low_content):
                    _add_stack(stack, cat, label)
                    _add_evidence(
                        evidence,
                        claim=f"Uses {label}",
                        category=cat,
                        confidence_tier="verified_repository",
                        file_path=f.path,
                        source_url=f.html_url,
                        snippet=f"Declared dependency matching '{sig}'",
                    )

        elif low_path.endswith("dockerfile") or "docker-compose" in low_path:
            _add_stack(stack, "devops", "Docker")
            if "postgres" in low_content or "pgvector" in low_content:
                _add_stack(stack, "databases", "PostgreSQL")
            if "redis" in low_content:
                _add_stack(stack, "databases", "Redis")
            _add_evidence(
                evidence,
                claim="Containerized build/orchestration setup",
                category="devops",
                confidence_tier="verified_repository",
                file_path=f.path,
                source_url=f.html_url,
                snippet=" | ".join(ln.strip() for ln in f.content.splitlines()[:3] if ln.strip()),
            )

        elif low_path.startswith(".github/workflows/"):
            _add_stack(stack, "devops", "CI/CD (GitHub Actions)")
            _add_evidence(
                evidence,
                claim="Automated GitHub Actions CI/CD workflow",
                category="devops",
                confidence_tier="verified_repository",
                file_path=f.path,
                source_url=f.html_url,
                snippet="Workflow automation present",
            )

    # 3. API & Architecture Indicators
    if stack["frontend"] and (stack["backend"] or stack["databases"]):
        arch_notes.append("Full-stack separation with frontend UI and backend/database layers.")
        _add_stack(stack, "apis", "REST APIs")
    elif stack["backend"] or any(
        label in stack["frameworks"] for label in ("FastAPI", "Django", "Flask")
    ):
        arch_notes.append("Backend service / API architecture detected.")
        _add_stack(stack, "apis", "REST APIs")
    elif stack["frontend"]:
        arch_notes.append("Frontend web client architecture detected.")

    if repo.is_fork:
        arch_notes.append(
            "Forked repository: contribution scope should be verified explicitly by user."
        )
    if repo.has_tests:
        dirs_lbl = ", ".join(repo.test_dirs) or "test dependencies"
        arch_notes.append(f"Automated testing structure detected ({dirs_lbl}).")
    if repo.has_ci:
        arch_notes.append(f"CI workflows configured ({', '.join(repo.ci_files[:3])}).")
    if repo.has_docker:
        arch_notes.append("Docker container configuration present for reproducible runtime.")

    # 4. Security Hygiene Indicators
    if repo.dotenv_committed:
        sec_notes.append(
            "Warning: '.env' file detected in repository tree — ensure secrets are never committed."
        )
    else:
        sec_notes.append("No root '.env' file committed in inspected repository tree.")
    if repo.env_example_present:
        sec_notes.append("Includes '.env.example' template for safe credential configuration.")
    if repo.license_spdx:
        sec_notes.append(f"Open-source license declared ({repo.license_spdx}).")
    if "Mypy Type Checking" in stack["devops"] or "TypeScript" in stack["languages"]:
        sec_notes.append("Static type checking enabled to reduce runtime type errors.")

    # 5. Documentation Quality Indicators
    has_install = any(
        kw in readme_text.lower()
        for kw in ("install", "setup", "quickstart", "getting started", "npm run", "pip install")
    )
    has_usage = any(
        kw in readme_text.lower() for kw in ("usage", "example", "api", "screenshot", "demo")
    )
    demo_links = [
        u
        for u in ([repo.homepage_url] + _DEPLOY_URL_RE.findall(readme_text))
        if u and "github.com" not in u.lower()
    ][:3]

    doc_summary = {
        "has_readme": repo.has_readme or bool(readme_text.strip()),
        "readme_chars": len(readme_text),
        "has_install_section": has_install,
        "has_usage_or_demo": has_usage,
        "license_spdx": repo.license_spdx,
        "demo_links": demo_links,
    }
    if readme_text.strip():
        _add_evidence(
            evidence,
            claim=f"Documentation inspected ({len(readme_text)} chars, install: {has_install})",
            category="documentation",
            confidence_tier="verified_repository",
            file_path=readme_path,
            source_url=readme_url,
            snippet=readme_text.splitlines()[0] if readme_text.splitlines() else "",
        )

    return RepoIntelligenceResult(
        readme_excerpt=readme_text[:1200],
        inspected_files_meta=inspected_meta,
        detected_stack=stack,
        architecture_notes=arch_notes,
        security_hygiene=sec_notes,
        documentation_summary=doc_summary,
        evidence_items=evidence[:20],
    )
