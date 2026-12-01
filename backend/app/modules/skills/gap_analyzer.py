"""Hybrid deterministic + semantic skill gap engine aggregating all verified user evidence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.ai.embeddings import EmbeddingService, cosine_similarity
from app.modules.ats.models import ATSReport
from app.modules.github.models import GitHubRepository
from app.modules.jobs.decoder import decode_jd_deterministic
from app.modules.jobs.models import JobPosting
from app.modules.profile.models import Profile
from app.modules.resume.schemas import ResumeContent
from app.modules.skills.taxonomy import (
    SKILL_TAXONOMY,
    TAXONOMY_BY_SLUG,
    SkillTaxonomySpec,
    normalize_skill_to_taxonomy,
    resolve_role_benchmark,
    text_matches_taxonomy,
)

STATUS_WEIGHTS: dict[str, float] = {
    "evidence_supported": 1.0,
    "self_reported": 0.65,
    "partially_matched": 0.45,
    "unknown": 0.15,
    "missing": 0.0,
}

IMPORTANCE_WEIGHTS: dict[str, float] = {
    "required": 2.0,
    "goal": 1.25,
    "preferred": 1.0,
}


@dataclass(frozen=True)
class ComputedGapItem:
    skill_name: str
    canonical_slug: str
    category: str
    importance: str
    evidence_status: str
    frequency_across_jds: int
    estimated_hours: int
    priority_rank: int
    prerequisites: list[str]
    evidence_sources: list[str]
    transferable_from: list[str]
    rationale: str


@dataclass(frozen=True)
class ComputedSkillGapReport:
    readiness_score: int
    coverage_pct: float
    scoring_methodology: dict[str, Any]
    summary_text: str
    next_actions: list[str]
    items: list[ComputedGapItem]


def _collect_candidate_artifacts(
    *,
    profile: Profile,
    resume_content: ResumeContent | None,
    github_repos: list[GitHubRepository],
) -> tuple[str, list[tuple[str, str]], dict[str, tuple[int, str]]]:
    """Gather (full_corpus, [(source_label, snippet)], {normalized_slug: (proficiency, label)})."""
    artifacts: list[tuple[str, str]] = []
    declared_skills: dict[str, tuple[int, str]] = {}

    if profile.summary:
        artifacts.append(("Profile Summary", profile.summary))
    for sk in profile.skills:
        node = normalize_skill_to_taxonomy(sk.name)
        if node is not None:
            declared_skills[node.slug] = (
                sk.proficiency,
                f"Profile Skill ({sk.name}, L{sk.proficiency})",
            )
    for exp in profile.experiences:
        lbl = f"Experience ({exp.role} @ {exp.company})"
        artifacts.append((lbl, f"{exp.role} {exp.bullets_md}"))
    for proj in profile.projects:
        lbl = f"Profile Project ({proj.name})"
        artifacts.append((lbl, f"{proj.name} {' '.join(proj.tech_stack)} {proj.bullets_md}"))
    for cert in profile.certifications:
        artifacts.append((f"Certification ({cert.name})", f"{cert.name} {cert.issuer}"))
    for edu in profile.educations:
        artifacts.append(
            (
                f"Education ({edu.institution})",
                f"{edu.degree} {edu.field_of_study} {edu.highlights_md}",
            )
        )

    if resume_content is not None:
        for s in resume_content.technical_skills + resume_content.soft_skills:
            node = normalize_skill_to_taxonomy(s)
            if node is not None and node.slug not in declared_skills:
                declared_skills[node.slug] = (3, f"Resume Skill List ({s})")
        for rexp in resume_content.experiences:
            artifacts.append(
                (f"Resume Experience ({rexp.role})", f"{rexp.role} {' '.join(rexp.bullets)}")
            )
        for rproj in resume_content.projects:
            artifacts.append(
                (
                    f"Resume Project ({rproj.name})",
                    f"{rproj.name} {' '.join(rproj.tech_stack)} {' '.join(rproj.bullets)}",
                )
            )

    for repo in github_repos:
        if repo.is_private:
            continue
        stack_items: list[str] = []
        for vals in (repo.detected_stack_json or {}).values():
            stack_items.extend(str(v) for v in vals)
        if stack_items or repo.description:
            artifacts.append(
                (
                    f"GitHub Repo ({repo.repo_full_name})",
                    f"{repo.primary_language} {' '.join(stack_items)} {' '.join(repo.topics)} "
                    f"{repo.description} {'tests' if repo.has_tests else ''} "
                    f"{'ci/cd github actions' if repo.has_ci else ''} "
                    f"{'docker' if repo.has_docker else ''}",
                )
            )

    corpus = "\n".join(text for _, text in artifacts if text)
    return corpus, artifacts, declared_skills


def _classify_skill_evidence(
    *,
    node: SkillTaxonomySpec,
    artifacts: list[tuple[str, str]],
    declared_skills: dict[str, tuple[int, str]],
    candidate_vec: list[float],
    node_vec: list[float],
) -> tuple[str, list[str], list[str], str]:
    """Return (evidence_status, evidence_sources, transferable_from, rationale)."""
    matched_artifact_sources: list[str] = []
    for src_label, snippet in artifacts:
        if text_matches_taxonomy(snippet.lower(), node):
            if src_label not in matched_artifact_sources:
                matched_artifact_sources.append(src_label)

    # Strong empirical evidence: GitHub repo artifact, Experience, Project, or Certification
    empirical = [
        s
        for s in matched_artifact_sources
        if s.startswith(
            ("GitHub Repo", "Experience", "Profile Project", "Resume ", "Certification")
        )
    ]
    if empirical:
        return (
            "evidence_supported",
            empirical[:5],
            [],
            f"Backed by documented artifacts in {', '.join(empirical[:3])}.",
        )

    # Self-reported in skills list with moderate/high confidence OR education mention
    if node.slug in declared_skills:
        prof_lvl, decl_label = declared_skills[node.slug]
        if prof_lvl <= 1:
            return (
                "unknown",
                [decl_label],
                [],
                f"Listed as beginner ({decl_label}) without documented projects or repos.",
            )
        return (
            "self_reported",
            [decl_label],
            [],
            f"Self-reported ({decl_label}); strengthen by adding a public project or task.",
        )

    if matched_artifact_sources:
        return (
            "self_reported",
            matched_artifact_sources[:3],
            [],
            f"Mentioned in {', '.join(matched_artifact_sources[:2])} without standalone proof.",
        )

    # Check related/prerequisite transferable skills ONLY when evidenced (with explicit caveat)
    transferable: list[str] = []
    for rel_slug, explanation in node.related_skills:
        rel_node = TAXONOMY_BY_SLUG.get(rel_slug)
        if rel_node is None:
            continue
        rel_matched = [s for s, snip in artifacts if text_matches_taxonomy(snip.lower(), rel_node)]
        if rel_matched or rel_slug in declared_skills:
            transferable.append(f"{rel_node.canonical_name}: {explanation}")

    if transferable:
        return (
            "partially_matched",
            [],
            transferable[:3],
            (
                f"No direct '{node.canonical_name}' evidence yet, though related foundation exists "
                f"({transferable[0]}). Transferable skills still require hands-on practice."
            ),
        )

    # Subtle semantic similarity check (local CPU embeddings) — never treated as verified competence
    sim = cosine_similarity(candidate_vec, node_vec)
    if sim >= 0.42:
        return (
            "unknown",
            [],
            [],
            f"Contextual portfolio overlap detected (cosine {sim:.2f}), but explicit evidence of "
            f"'{node.canonical_name}' is unconfirmed.",
        )

    return (
        "missing",
        [],
        [],
        f"No documented or self-reported evidence of '{node.canonical_name}' found yet.",
    )


def compute_hybrid_skill_gaps(
    *,
    profile: Profile,
    resume_content: ResumeContent | None,
    github_repos: list[GitHubRepository],
    jobs: list[JobPosting],
    ats_reports: list[ATSReport],
    target_role: str,
    career_goal_label: str,
    learning_mode: str,
    custom_target_skills: list[str],
    available_weekly_hours: int,
    embedder: EmbeddingService,
) -> ComputedSkillGapReport:
    """Evaluate normalized target competencies against multi-source candidate evidence."""
    corpus, artifacts, declared_skills = _collect_candidate_artifacts(
        profile=profile, resume_content=resume_content, github_repos=github_repos
    )

    # 1. Assemble target requirements (Role Benchmark + Selected JDs + ATS Gaps + Custom Skills)
    target_reqs: dict[str, dict[str, Any]] = {}

    def _register_req(slug: str, importance: str, freq_delta: int = 1) -> None:
        node = TAXONOMY_BY_SLUG.get(slug)
        if node is None:
            return
        cur = target_reqs.get(slug)
        if cur is None:
            target_reqs[slug] = {
                "node": node,
                "importance": importance,
                "freq": freq_delta,
            }
        else:
            cur["freq"] += freq_delta
            if importance == "required" or (
                importance == "goal" and cur["importance"] == "preferred"
            ):
                cur["importance"] = importance

    bench_req, bench_pref = resolve_role_benchmark(target_role)
    if not jobs and not custom_target_skills:
        for s in bench_req:
            _register_req(s, "required", 1)
        for s in bench_pref:
            _register_req(s, "preferred", 1)
    else:
        # Blend core placement/role benchmarks lightly alongside explicit JDs
        for s in bench_req[:4]:
            _register_req(s, "preferred", 1)

    for job in jobs:
        if job.decoding is not None:
            reqs = list(job.decoding.required_skills)
            prefs = list(job.decoding.preferred_skills)
        else:
            det = decode_jd_deterministic(
                title=job.title,
                location=job.location,
                description=job.raw_description,
                employment_type=job.employment_type,
                work_mode=job.work_mode,
            )
            reqs = det.required_skills
            prefs = det.preferred_skills
        for raw_s in reqs:
            node = normalize_skill_to_taxonomy(raw_s)
            if node is not None:
                _register_req(node.slug, "required", 1)
        for raw_p in prefs:
            node = normalize_skill_to_taxonomy(raw_p)
            if node is not None:
                _register_req(node.slug, "preferred", 1)

    for raw_c in custom_target_skills:
        node = normalize_skill_to_taxonomy(raw_c)
        if node is not None:
            _register_req(node.slug, "goal", 1)

    # Campus placement & student modes always include interview readiness competencies
    if learning_mode in ("campus_placement", "college_student", "fresher"):
        for slug in ("project-defense", "hr-behavioral", "communication"):
            if slug not in target_reqs:
                _register_req(slug, "preferred", 1)

    # Pull missing keywords surfaced in recent ATS reports if matching taxonomy
    for ats in ats_reports[:2]:
        for miss in (ats.missing_skills_json or [])[:8]:
            node = normalize_skill_to_taxonomy(miss)
            if node is not None and node.slug not in target_reqs:
                _register_req(node.slug, "preferred", 1)

    # Guarantee non-empty normalized set
    if not target_reqs:
        for fallback_spec in SKILL_TAXONOMY[:6]:
            _register_req(fallback_spec.slug, "required", 1)

    # 2. Local semantic vector alignment
    candidate_vec, emb_model = embedder.embed_text(
        corpus or f"{profile.headline} {', '.join(declared_skills)}"
    )
    role_text = (
        f"{target_role} {career_goal_label} "
        + " ".join(v["node"].canonical_name for v in target_reqs.values())
    )
    role_vec, _ = embedder.embed_text(role_text)
    semantic_pct = round(max(0.0, min(100.0, cosine_similarity(candidate_vec, role_vec) * 135.0)))

    # 3. Classify each skill & compute documented weights
    classified: list[tuple[float, ComputedGapItem]] = []
    earned_weight = 0.0
    max_weight = 0.0
    supported_count = 0

    for slug, info in target_reqs.items():
        spec: SkillTaxonomySpec = info["node"]
        importance = str(info["importance"])
        freq = int(info["freq"])

        node_vec, _ = embedder.embed_text(
            f"{spec.canonical_name} {spec.category} {' '.join(spec.aliases)}"
        )
        status, ev_srcs, transf, rationale = _classify_skill_evidence(
            node=spec,
            artifacts=artifacts,
            declared_skills=declared_skills,
            candidate_vec=candidate_vec,
            node_vec=node_vec,
        )

        item_weight = IMPORTANCE_WEIGHTS.get(importance, 1.0) + max(0, freq - 1) * 0.35
        status_mult = STATUS_WEIGHTS.get(status, 0.0)
        max_weight += item_weight
        earned_weight += item_weight * status_mult
        if status == "evidence_supported":
            supported_count += 1

        # Higher priority_score = bigger urgency to study
        gap_urgency = (1.0 - status_mult) * item_weight * 100.0
        # Slight boost for foundational prerequisites so learners build fundamentals first
        if not spec.prerequisites and status_mult < 0.7:
            gap_urgency += 12.0

        item = ComputedGapItem(
            skill_name=spec.canonical_name,
            canonical_slug=slug,
            category=spec.category,
            importance=importance,
            evidence_status=status,
            frequency_across_jds=freq,
            estimated_hours=spec.default_hours,
            priority_rank=1,
            prerequisites=list(spec.prerequisites),
            evidence_sources=ev_srcs,
            transferable_from=transf,
            rationale=rationale,
        )
        classified.append((gap_urgency, item))

    classified.sort(key=lambda pair: (-pair[0], pair[1].estimated_hours, pair[1].skill_name))

    ranked_items: list[ComputedGapItem] = []
    for idx, (_, raw_item) in enumerate(classified, start=1):
        ranked_items.append(
            ComputedGapItem(
                skill_name=raw_item.skill_name,
                canonical_slug=raw_item.canonical_slug,
                category=raw_item.category,
                importance=raw_item.importance,
                evidence_status=raw_item.evidence_status,
                frequency_across_jds=raw_item.frequency_across_jds,
                estimated_hours=raw_item.estimated_hours,
                priority_rank=idx,
                prerequisites=raw_item.prerequisites,
                evidence_sources=raw_item.evidence_sources,
                transferable_from=raw_item.transferable_from,
                rationale=raw_item.rationale,
            )
        )

    coverage_pct = round((earned_weight / max_weight) * 100.0, 1) if max_weight > 0 else 0.0
    evidence_strength_pct = round((supported_count / len(ranked_items)) * 100.0, 1)
    readiness_score = round(
        0.65 * coverage_pct + 0.20 * evidence_strength_pct + 0.15 * semantic_pct
    )

    gaps = [
        i for i in ranked_items if i.evidence_status in ("missing", "unknown", "partially_matched")
    ]
    next_actions: list[str] = []
    for g in gaps[:4]:
        st_lbl = g.evidence_status.replace("_", " ")
        next_actions.append(
            f"Close {g.importance} gap in {g.skill_name} (~{g.estimated_hours}h · {st_lbl})."
        )
    self_only = [i for i in ranked_items if i.evidence_status == "self_reported"]
    if self_only:
        names = ", ".join(s.skill_name for s in self_only[:3])
        next_actions.append(
            f"Substantiate self-reported skill(s) ({names}) with a tested project or GitHub repo."
        )
    if not next_actions:
        next_actions.append("Focus on mock coding drills and project walkthroughs to stay sharp.")

    methodology = {
        "formula": (
            "0.65 * weighted_skill_coverage + 0.20 * verified_evidence_ratio "
            "+ 0.15 * semantic_alignment"
        ),
        "importance_weights": IMPORTANCE_WEIGHTS,
        "evidence_multipliers": STATUS_WEIGHTS,
        "jd_frequency_bonus": 0.35,
        "weighted_coverage_pct": coverage_pct,
        "verified_evidence_ratio_pct": evidence_strength_pct,
        "semantic_alignment_pct": semantic_pct,
        "embedding_model": emb_model,
        "weekly_study_hours_context": available_weekly_hours,
        "limitations": (
            "Keyword/repository evidence cannot measure deep conceptual fluency, "
            "algorithmic speed, or solo contribution without hands-on assessment."
        ),
    }

    mode_lbl = learning_mode.replace("_", " ")
    summary = (
        f"Analyzed {len(ranked_items)} competencies for '{target_role}' ({mode_lbl}). "
        f"Weighted skill coverage: {coverage_pct}% (Readiness: {readiness_score}/100). "
        f"Artifact-backed: {supported_count}/{len(ranked_items)}; Priority gaps: {len(gaps)}."
    )

    return ComputedSkillGapReport(
        readiness_score=readiness_score,
        coverage_pct=coverage_pct,
        scoring_methodology=methodology,
        summary_text=summary,
        next_actions=next_actions,
        items=ranked_items,
    )
