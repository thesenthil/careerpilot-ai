"""Deterministic & AI-hybrid Portfolio Reviewer with 4-tier evidence separation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.modules.github.models import GitHubRepository
from app.modules.profile.models import Profile


@dataclass(frozen=True)
class DeterministicPortfolioReview:
    """Explainable readiness scores, strongest repos, recommendations & evidence map."""

    readiness_score: int
    category_scores: dict[str, int]
    strongest_projects: list[dict[str, Any]]
    missing_evidence: list[str]
    recommendations: dict[str, list[str]]
    resume_project_suggestions: list[dict[str, Any]]
    evidence_breakdown: dict[str, list[str]]
    ai_review_summary: str


def _collect_all_stack_items(repo: GitHubRepository) -> list[str]:
    items: list[str] = []
    for bucket in (repo.detected_stack_json or {}).values():
        for val in bucket:
            if val not in items:
                items.append(val)
    return items


def _repo_engineering_score(repo: GitHubRepository, target_role_low: str) -> int:
    """Score engineering quality strictly on verifiable artifacts (NOT stars/followers)."""
    doc_sum = repo.documentation_summary_json or {}
    readme_chars = int(doc_sum.get("readme_chars", 0) or 0)
    score = 18 if not repo.is_fork else 6
    if repo.has_readme:
        score += 14 if readme_chars >= 400 else 8
    if doc_sum.get("has_install_section"):
        score += 8
    if doc_sum.get("has_usage_or_demo"):
        score += 6
    if repo.has_tests:
        score += 18
    if repo.has_ci:
        score += 14
    if repo.has_docker:
        score += 10
    if repo.license_spdx:
        score += 6
    if repo.homepage_url or doc_sum.get("demo_links"):
        score += 6
    stack_low = " ".join(_collect_all_stack_items(repo) + repo.topics).lower()
    role_words = [w for w in target_role_low.split() if len(w) >= 3]
    if role_words and any(w in stack_low for w in role_words):
        score += 8
    return min(100, score)


def evaluate_portfolio_deterministic(
    *,
    repos: list[GitHubRepository],
    profile: Profile | None,
    target_role: str,
) -> DeterministicPortfolioReview:
    """Compute explainable category scores, missing evidence, and unapproved resume suggestions."""
    selected = [r for r in repos if r.selected_for_report and not r.is_private]
    if not selected:
        selected = [r for r in repos if not r.is_private]

    target_low = (target_role or "software engineer").lower()
    if not selected:
        return DeterministicPortfolioReview(
            readiness_score=0,
            category_scores={
                "project_relevance": 0,
                "project_diversity": 0,
                "documentation_completeness": 0,
                "technical_evidence": 0,
                "testing_indicators": 0,
                "deployment_evidence": 0,
                "maintainability_security": 0,
                "portfolio_presentation": 0,
                "resume_relevance": 0,
            },
            strongest_projects=[],
            missing_evidence=["No public repositories selected for portfolio evaluation."],
            recommendations={
                "readme_improvements": [
                    "Publish at least 2 original public repositories with setup guides."
                ],
                "testing_improvements": ["Add automated unit/integration test suites."],
                "deployment_improvements": ["Add Dockerfile and live demo URLs where feasible."],
                "portfolio_organization": [
                    "Select non-fork projects representing your target role."
                ],
                "prioritized_checklist": [
                    "1. Push an original project with README.md, tests, and clear stack."
                ],
            },
            resume_project_suggestions=[],
            evidence_breakdown={
                "verified_repository": [],
                "inferred_experience": [],
                "self_reported": [s.name for s in (profile.skills if profile else [])],
                "missing": ["Public repository artifacts"],
            },
            ai_review_summary="No public repositories available to review.",
        )

    total = len(selected)
    originals = [r for r in selected if not r.is_fork]
    with_readme = [r for r in selected if r.has_readme]
    with_install = [
        r for r in selected if (r.documentation_summary_json or {}).get("has_install_section")
    ]
    with_tests = [r for r in selected if r.has_tests]
    with_ci = [r for r in selected if r.has_ci]
    with_docker = [r for r in selected if r.has_docker]
    with_license = [r for r in selected if bool(r.license_spdx)]
    with_demo = [
        r
        for r in selected
        if bool(r.homepage_url) or bool((r.documentation_summary_json or {}).get("demo_links"))
    ]
    clean_env = [r for r in selected if not r.injection_flagged]

    all_stack: list[str] = []
    domain_buckets: set[str] = set()
    role_tokens = [w for w in target_low.split() if len(w) >= 3]
    relevant_count = 0

    for r in selected:
        r_stack = _collect_all_stack_items(r)
        for item in r_stack:
            if item not in all_stack:
                all_stack.append(item)
        stack_map = r.detected_stack_json or {}
        for dom in ("frontend", "backend", "databases", "ai_ml", "devops", "apis"):
            if stack_map.get(dom):
                domain_buckets.add(dom)
        hay = " ".join(r_stack + r.topics + [r.description]).lower()
        if any(tok in hay for tok in role_tokens):
            relevant_count += 1

    cat_relevance = round(min(100.0, (relevant_count / total) * 85 + (15 if originals else 0)))
    cat_diversity = round(min(100.0, len(domain_buckets) * 18 + min(28, len(originals) * 12)))
    cat_docs = round(
        min(
            100.0,
            (len(with_readme) / total) * 45
            + (len(with_install) / total) * 35
            + (len(with_license) / total) * 20,
        )
    )
    cat_tech = round(min(100.0, 25 + len(all_stack) * 7))
    cat_tests = round((len(with_tests) / total) * 100)
    cat_deploy = round(
        min(
            100.0,
            (len(with_docker) / total) * 40
            + (len(with_ci) / total) * 35
            + (len(with_demo) / total) * 25,
        )
    )
    cat_maint = round(
        min(
            100.0,
            (len(with_ci) / total) * 40
            + (len(clean_env) / total) * 35
            + (len(with_license) / total) * 25,
        )
    )
    cat_pres = round(
        min(
            100.0,
            (len(originals) / total) * 45
            + (len([r for r in selected if r.description]) / total) * 30
            + (len([r for r in selected if r.topics]) / total) * 25,
        )
    )
    cat_resume = round((cat_relevance * 0.45) + (cat_tech * 0.30) + (cat_tests * 0.25))

    category_scores = {
        "project_relevance": cat_relevance,
        "project_diversity": cat_diversity,
        "documentation_completeness": cat_docs,
        "technical_evidence": cat_tech,
        "testing_indicators": cat_tests,
        "deployment_evidence": cat_deploy,
        "maintainability_security": cat_maint,
        "portfolio_presentation": cat_pres,
        "resume_relevance": cat_resume,
    }
    readiness = round(
        cat_relevance * 0.16
        + cat_diversity * 0.10
        + cat_docs * 0.14
        + cat_tech * 0.14
        + cat_tests * 0.14
        + cat_deploy * 0.10
        + cat_maint * 0.08
        + cat_pres * 0.06
        + cat_resume * 0.08
    )

    scored_repos = sorted(
        selected, key=lambda r: _repo_engineering_score(r, target_low), reverse=True
    )
    strongest_projects: list[dict[str, Any]] = []
    resume_suggestions: list[dict[str, Any]] = []

    for r in scored_repos[:4]:
        r_stack = _collect_all_stack_items(r)
        r_score = _repo_engineering_score(r, target_low)
        highlights: list[str] = []
        if r.has_tests:
            highlights.append("Automated tests verified")
        if r.has_ci:
            highlights.append("CI workflow verified")
        if r.has_docker:
            highlights.append("Docker config verified")
        if r.has_readme:
            highlights.append("README inspected")
        strongest_projects.append(
            {
                "repo_full_name": r.repo_full_name,
                "repo_name": r.repo_name,
                "html_url": r.html_url,
                "evidence_score": r_score,
                "is_fork": r.is_fork,
                "primary_language": r.primary_language,
                "highlights": highlights,
                "tech_stack": r_stack[:8],
            }
        )

        # Resume suggestion grounded strictly in inspected repo signals (never fabricated impact %)
        stack_phrase = ", ".join(r_stack[:5]) or r.primary_language or "software engineering"
        desc_base = r.description.strip() or f"Developed {r.repo_name} using {stack_phrase}"
        bullets = [f"Engineered {r.repo_name} utilizing {stack_phrase} ({desc_base[:120]})."]
        if r.has_tests or r.has_ci:
            qa_parts = [
                p
                for p in (
                    "automated tests" if r.has_tests else "",
                    "CI workflows" if r.has_ci else "",
                )
                if p
            ]
            bullets.append(
                f"Integrated {' and '.join(qa_parts)} verified in public repository manifests."
            )
        if r.has_docker:
            bullets.append("Configured Docker runtime setup for reproducible deployment.")

        resume_suggestions.append(
            {
                "repo_full_name": r.repo_full_name,
                "project_name": r.repo_name,
                "url": r.html_url,
                "tech_stack": r_stack[:8],
                "recruiter_summary": (
                    f"{r.repo_name}: {desc_base[:160]} — evidenced with {stack_phrase}."
                ),
                "resume_bullets": bullets,
                "approval_required": True,
            }
        )

    missing_evidence: list[str] = []
    readme_improvements: list[str] = []
    testing_improvements: list[str] = []
    deployment_improvements: list[str] = []
    org_improvements: list[str] = []
    checklist: list[str] = []

    if len(with_tests) < total:
        missing_evidence.append(
            f"{total - len(with_tests)}/{total} selected repos lack automated test files."
        )
        testing_improvements.append(
            "Add unit/integration tests (`tests/` with PyTest/Vitest/Jest) to flagship repos."
        )
        checklist.append("High: Add automated tests to unverified flagship repositories.")
    if len(with_ci) == 0:
        missing_evidence.append("No GitHub Actions CI workflows detected across selected repos.")
        testing_improvements.append(
            "Add `.github/workflows/ci.yml` running lint, typecheck, and tests on every push."
        )
        checklist.append("High: Configure automated CI checks via GitHub Actions.")
    if len(with_install) < total:
        missing_evidence.append(
            f"{total - len(with_install)}/{total} repos lack clear Setup instructions."
        )
        readme_improvements.append(
            "Document architecture overview, local setup steps, and examples in README.md."
        )
        checklist.append("Medium: Expand README with architecture diagram & local setup steps.")
    if len(with_docker) == 0 or len(with_demo) == 0:
        missing_evidence.append("Limited deployment evidence (demo URL or Dockerfile missing).")
        deployment_improvements.append(
            "Add a production Dockerfile / compose file and link a working demo URL."
        )
        checklist.append("Medium: Add Dockerfile or live deployment link for verification.")
    if len(with_license) < total:
        org_improvements.append("Add an explicit open-source LICENSE file (e.g., MIT/Apache-2.0).")
    if len(originals) < total:
        org_improvements.append(
            "Highlight original authored repositories ahead of forked repositories on your profile."
        )

    if not checklist:
        checklist.append(
            "Maintain existing tests, CI, and docs while keeping projects aligned with target role."
        )

    # 4-tier evidence breakdown
    verified_claims: list[str] = []
    inferred_claims: list[str] = []
    for r in selected:
        for ev in r.evidence_items_json or []:
            lbl = f"{ev.get('claim', '')} ({r.repo_name}:{ev.get('file_path', '')})"
            if lbl not in verified_claims:
                verified_claims.append(lbl)
        for note in r.architecture_notes_json or []:
            if note not in inferred_claims:
                inferred_claims.append(note)

    profile_skills = [s.name for s in (profile.skills if profile else [])]
    stack_lower = {item.lower() for item in all_stack}
    self_reported_only = [s for s in profile_skills if s.lower() not in stack_lower]

    evidence_breakdown = {
        "verified_repository": verified_claims[:18],
        "inferred_experience": inferred_claims[:10],
        "self_reported": self_reported_only[:15],
        "missing": missing_evidence[:8],
    }

    summary = (
        f"Evaluated {total} public repository snapshot(s) for '{target_role}'. "
        f"Portfolio Readiness Estimate: {readiness}/100 (artifact-based, not an employer rating). "
        f"Detected {len(all_stack)} stack items; {len(with_tests)}/{total} include tests "
        f"and {len(with_ci)}/{total} include CI."
    )

    return DeterministicPortfolioReview(
        readiness_score=readiness,
        category_scores=category_scores,
        strongest_projects=strongest_projects,
        missing_evidence=missing_evidence,
        recommendations={
            "readme_improvements": readme_improvements,
            "testing_improvements": testing_improvements,
            "deployment_improvements": deployment_improvements,
            "portfolio_organization": org_improvements,
            "prioritized_checklist": checklist,
        },
        resume_project_suggestions=resume_suggestions,
        evidence_breakdown=evidence_breakdown,
        ai_review_summary=summary,
    )
