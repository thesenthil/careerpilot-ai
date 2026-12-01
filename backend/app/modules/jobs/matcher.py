"""Explainable hybrid job-to-candidate matching combining skill rules and vector similarity."""

from __future__ import annotations

from dataclasses import dataclass

from app.ai.embeddings import cosine_similarity
from app.modules.ats.analyzer import _SKILL_CATALOG, _match_alias
from app.modules.jobs.decoder import decode_jd_deterministic
from app.modules.jobs.models import JobPosting
from app.modules.jobs.schemas import JobConstraintCheck, JobEvidenceItem, JobMatchOut
from app.modules.profile.models import Profile
from app.modules.resume.schemas import ResumeContent


@dataclass(frozen=True)
class CandidateEvidenceBundle:
    corpus_text: str
    skill_texts: list[tuple[str, str]]  # (source_label, text_snippet)
    experience_level: str
    desired_locations: list[str]
    work_modes: list[str]
    employment_types: list[str]


def build_candidate_bundle(
    *, profile: Profile, resume_content: ResumeContent | None = None
) -> CandidateEvidenceBundle:
    """Aggregate verified evidence from Master Profile + optional ResumeContent."""
    items: list[tuple[str, str]] = []
    if profile.headline:
        items.append(("Profile Headline", profile.headline))
    if profile.summary:
        items.append(("Profile Summary", profile.summary))
    for sk in profile.skills:
        items.append((f"Profile Skill ({sk.skill_type})", sk.name))
    for exp in profile.experiences:
        items.append((f"Experience ({exp.role} @ {exp.company})", f"{exp.role} {exp.bullets_md}"))
    for proj in profile.projects:
        items.append((f"Project ({proj.name})", f"{' '.join(proj.tech_stack)} {proj.bullets_md}"))
    for edu in profile.educations:
        items.append(("Education", f"{edu.degree} {edu.field_of_study} {edu.institution}"))

    if resume_content is not None:
        if resume_content.summary:
            items.append(("Resume Summary", resume_content.summary))
        for s in resume_content.technical_skills + resume_content.soft_skills:
            items.append(("Resume Skill", s))
        for rexp in resume_content.experiences:
            items.append(
                (
                    f"Resume Experience ({rexp.role})",
                    f"{rexp.role} {' '.join(rexp.bullets)}",
                )
            )
        for rproj in resume_content.projects:
            items.append(
                (
                    f"Resume Project ({rproj.name})",
                    f"{rproj.name} {' '.join(rproj.tech_stack)} {' '.join(rproj.bullets)}",
                )
            )

    prefs = profile.career_preferences_json or {}
    corpus = "\n".join(text for _, text in items if text)
    return CandidateEvidenceBundle(
        corpus_text=corpus,
        skill_texts=items,
        experience_level=profile.experience_level or "entry",
        desired_locations=[str(x).lower() for x in prefs.get("desired_locations", [])],
        work_modes=[str(x).lower() for x in prefs.get("work_modes", [])],
        employment_types=[str(x).lower() for x in prefs.get("employment_types", [])],
    )


def _find_candidate_evidence(bundle: CandidateEvidenceBundle, skill: str) -> tuple[str, str]:
    aliases = _SKILL_CATALOG.get(skill, (skill.lower(),))
    for label, text in bundle.skill_texts:
        low = text.lower()
        if any(_match_alias(low, a) for a in aliases):
            return label, text.strip()[:140]
    if any(_match_alias(bundle.corpus_text.lower(), a) for a in aliases):
        return "Candidate Profile", f"Evidenced {skill} in profile/resume."
    return "", ""


def compute_hybrid_job_match(
    *,
    job: JobPosting,
    bundle: CandidateEvidenceBundle,
    candidate_embedding: list[float] | None,
    job_embedding: list[float] | None,
    semantic_similarity_override: float | None,
    embedding_model: str,
    pgvector_used: bool,
) -> JobMatchOut:
    """Compute transparent 0-100 compatibility score (never a hiring probability)."""
    if job.decoding is not None:
        req_skills = list(job.decoding.required_skills)
        pref_skills = list(job.decoding.preferred_skills)
        exp_min = job.decoding.experience_years_min
        seniority = job.decoding.seniority_label
    else:
        det = decode_jd_deterministic(
            title=job.title,
            location=job.location,
            description=job.raw_description,
            employment_type=job.employment_type,
            work_mode=job.work_mode,
        )
        req_skills = det.required_skills
        pref_skills = det.preferred_skills
        exp_min = det.experience_years_min
        seniority = det.seniority_label

    matched_reqs: list[str] = []
    missing_reqs: list[str] = []
    evidence: list[JobEvidenceItem] = []

    for sk in req_skills:
        src, snip = _find_candidate_evidence(bundle, sk)
        if src:
            matched_reqs.append(sk)
            evidence.append(
                JobEvidenceItem(
                    requirement=sk,
                    requirement_type="required",
                    matched=True,
                    evidence_source=src,
                    evidence_snippet=snip,
                )
            )
        else:
            missing_reqs.append(sk)
            evidence.append(
                JobEvidenceItem(
                    requirement=sk,
                    requirement_type="required",
                    matched=False,
                    evidence_source="",
                    evidence_snippet="Missing from verified profile/resume skills and projects.",
                )
            )

    pref_hits = 0
    for sk in pref_skills:
        src, snip = _find_candidate_evidence(bundle, sk)
        if src:
            pref_hits += 1
            matched_reqs.append(sk)
            evidence.append(
                JobEvidenceItem(
                    requirement=sk,
                    requirement_type="preferred",
                    matched=True,
                    evidence_source=src,
                    evidence_snippet=snip,
                )
            )
        else:
            missing_reqs.append(sk)

    total_weight = len(req_skills) * 2 + len(pref_skills)
    earned_weight = len([r for r in req_skills if r in matched_reqs]) * 2 + pref_hits
    skill_score = round((earned_weight / total_weight) * 100) if total_weight > 0 else 72

    sim = (
        semantic_similarity_override
        if semantic_similarity_override is not None
        else cosine_similarity(candidate_embedding, job_embedding)
    )
    # Normalize typical MiniLM cosine similarity (0.15..0.80) into an intuitive 0..100 scale
    semantic_score = round(max(0.0, min(100.0, (sim * 135.0))))

    # Experience alignment
    cand_lv = bundle.experience_level.lower()
    if job.is_fresher_friendly or seniority in ("student", "fresher") or (exp_min or 0) <= 1:
        exp_score = 92 if cand_lv in ("student", "fresher", "entry") else 82
    elif (exp_min or 0) >= 3 and cand_lv in ("student", "fresher"):
        exp_score = 42
    else:
        exp_score = 78

    # Constraint alignment (location, work mode, employment type)
    constraints: list[JobConstraintCheck] = []
    constraint_pts = 0
    constraint_total = 0

    if bundle.work_modes:
        constraint_total += 1
        ok = job.work_mode in bundle.work_modes or job.work_mode == "unknown"
        if ok:
            constraint_pts += 1
        constraints.append(
            JobConstraintCheck(
                label="Work Mode",
                status="matched" if ok else "mismatch",
                detail=f"Job is {job.work_mode}; preferences: {', '.join(bundle.work_modes)}",
            )
        )
    if bundle.desired_locations:
        constraint_total += 1
        loc_low = job.location.lower()
        pref_india_remote = any(
            "india" in d or "remote" in d for d in bundle.desired_locations
        )
        ok = any(loc in loc_low for loc in bundle.desired_locations) or (
            job.is_india_friendly and pref_india_remote
        )
        if ok:
            constraint_pts += 1
        constraints.append(
            JobConstraintCheck(
                label="Location Fit",
                status="matched" if ok else "partial",
                detail=f"Job location: {job.location or 'Not specified'}",
            )
        )
    if job.is_india_friendly:
        constraints.append(
            JobConstraintCheck(
                label="India / Remote Eligibility",
                status="matched",
                detail="Posting supports India / APAC or worldwide remote applicants.",
            )
        )
    pref_score = round((constraint_pts / constraint_total) * 100) if constraint_total > 0 else 85

    overall = round(
        skill_score * 0.44 + semantic_score * 0.28 + exp_score * 0.14 + pref_score * 0.14
    )
    overall = max(0, min(100, overall))

    suggestions: list[str] = []
    if missing_reqs:
        suggestions.append(
            f"Close top skill gaps before applying: {', '.join(missing_reqs[:4])} "
            "(only claim skills you genuinely practice in projects or coursework)."
        )
    if exp_score < 60:
        suggestions.append(
            "Role asks for senior/multi-year experience; tailor resume to highlight production "
            "ownership & architecture depth, or target fresher/entry roles."
        )
    if not suggestions:
        suggestions.append(
            "Strong skill overlap — use AI Application Copilot & ATS Analyzer to tailor "
            "verified project bullets specifically to this posting."
        )

    return JobMatchOut(
        job_posting_id=job.id,
        profile_id=None,
        compatibility_score=overall,
        skill_overlap_score=skill_score,
        semantic_similarity_score=semantic_score,
        experience_alignment_score=exp_score,
        preference_fit_score=pref_score,
        matched_requirements=matched_reqs,
        missing_requirements=missing_reqs,
        evidence=evidence[:15],
        constraint_checks=constraints,
        improvement_suggestions=suggestions,
        embedding_model=embedding_model,
        pgvector_used=pgvector_used,
    )
