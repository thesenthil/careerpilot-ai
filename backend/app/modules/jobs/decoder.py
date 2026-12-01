"""Deterministic Job Description Decoder with salary, terminology, eligibility, and flags."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from app.modules.ats.analyzer import _SKILL_CATALOG, _match_alias, _split_jd_requirements
from app.modules.jobs.schemas import TerminologyExplanation

_SALARY_PATTERNS = (
    re.compile(r"(?:\$|USD\s*)\d[\d,]*(?:k)?(?:\s*[-–to]+\s*(?:\$|USD\s*)?\d[\d,]*(?:k)?)?", re.I),
    re.compile(
        r"(?:₹|INR\s*|Rs\.?\s*)\d[\d,.]*(?:\s*(?:[-–to]+\s*\d[\d,.]*)?\s*(?:LPA|lakhs?|k))?",
        re.I,
    ),
    re.compile(r"\b\d+(?:\.\d+)?\s*[-–to]+\s*\d+(?:\.\d+)?\s*LPA\b", re.I),
)

_EXP_RANGE_RE = re.compile(
    r"(\d+)\s*(?:[-–to]+\s*(\d+))?\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:exp|experience)",
    re.I,
)

_EDU_CUES: tuple[tuple[str, str], ...] = (
    ("b.tech", "B.Tech / B.E. in Computer Science or related field"),
    ("b.e.", "B.E. / B.Tech in Engineering"),
    ("bachelor", "Bachelor's degree in Computer Science or related field"),
    ("b.s.", "B.S. in Computer Science / STEM"),
    ("master", "Master's degree (preferred or equivalent experience)"),
    ("m.tech", "M.Tech / Master's degree"),
    ("bca", "BCA / MCA or equivalent CS degree"),
    ("mca", "MCA / CS graduate degree"),
    ("final year", "Open to final-year students / upcoming graduates"),
    ("2025", "Targeted at 2025 graduating batch / freshers"),
    ("2026", "Targeted at 2026 graduating batch / interns"),
)

_TERMINOLOGY_GLOSSARY: dict[str, tuple[str, str]] = {
    "CI/CD": ("ci/cd", "Automated build, test, and deployment pipelines (e.g., GitHub Actions)."),
    "REST APIs": ("rest", "HTTP endpoints exchanging JSON payloads using standard verbs."),
    "Microservices": ("microservices", "Modular services deployed and scaled independently."),
    "Docker": ("docker", "Container packaging ensuring consistent local-to-cloud execution."),
    "Kubernetes": ("kubernetes", "Container orchestrator managing scaling, rollouts, and health."),
    "PostgreSQL": ("postgres", "Production ACID relational database supporting pgvector & SQL."),
    "Redis": ("redis", "In-memory cache and rate-limit / pub-sub store for low latency."),
    "GraphQL": ("graphql", "Typed query language enabling clients to request exact API fields."),
    "RAG": ("rag", "Retrieval-Augmented Generation grounding LLM answers in retrieved docs."),
    "Agile / Scrum": ("agile", "Iterative sprint planning, code reviews, and weekly releases."),
}

_RED_FLAG_RULES: tuple[tuple[str, str], ...] = (
    ("unpaid", "Mentions unpaid compensation — verify stipend or academic credit terms."),
    ("security deposit", "Mentions deposit/bond fee — caution advised against upfront fees."),
    ("training fee", "Mentions training charges — legitimate employers do not charge applicants."),
    ("24/7", "Expects round-the-clock on-call/availability — clarify shift rotation."),
    ("rockstar", "Uses 'rockstar/ninja' buzzwords — check day-to-day scope clarity."),
    ("10x", "Uses vague hype language ('10x') — ask about engineering onboarding & mentorship."),
)

_INDIA_CUES = (
    "india",
    "bengaluru",
    "bangalore",
    "hyderabad",
    "pune",
    "mumbai",
    "delhi",
    "ncr",
    "noida",
    "gurgaon",
    "gurugram",
    "chennai",
    "kolkata",
    "inr",
    "lpa",
    "₹",
    "ist",
    "anywhere",
    "worldwide",
)

_FRESHER_CUES = (
    "intern",
    "internship",
    "fresher",
    "freshers",
    "new grad",
    "entry level",
    "entry-level",
    "0-1 year",
    "0-2 year",
    "campus",
    "graduate engineer",
    "sde-1",
    "sde 1",
    "junior",
)


@dataclass(frozen=True)
class DeterministicJDDecode:
    required_skills: list[str]
    preferred_skills: list[str]
    experience_years_min: int | None
    experience_years_max: int | None
    seniority_label: str
    eligibility_summary: str
    education_requirements: list[str]
    salary_info: str
    responsibilities: list[str]
    terminology_explained: list[TerminologyExplanation]
    interview_topics: list[str]
    red_flags: list[str]
    is_india_friendly: bool
    is_fresher_friendly: bool
    detected_work_mode: str
    detected_employment_type: str


def compute_job_dedupe_hash(
    *, title: str, company: str, location: str, external_id: str = ""
) -> str:
    """Create stable deduplication digest for normalized posting identity."""
    if external_id.strip():
        key = f"ext:{company.strip().lower()}|{external_id.strip().lower()}"
    else:
        norm_title = re.sub(r"\s+", " ", title.strip().lower())
        norm_comp = re.sub(r"\s+", " ", company.strip().lower())
        norm_loc = re.sub(r"\s+", " ", location.strip().lower())
        key = f"nat:{norm_title}|{norm_comp}|{norm_loc}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def infer_job_classification(
    *, title: str, location: str, description: str, employment_type: str, work_mode: str
) -> tuple[bool, bool, str, str, str]:
    """Infer India/fresher suitability, work mode, employment type, and experience level."""
    combined = f"{title}\n{location}\n{description}".lower()
    india_friendly = any(cue in combined for cue in _INDIA_CUES)
    fresher_friendly = any(cue in combined for cue in _FRESHER_CUES)

    detected_mode = work_mode
    if detected_mode == "unknown":
        if "remote" in combined or "work from home" in combined or "wfh" in combined:
            detected_mode = "remote"
        elif "hybrid" in combined:
            detected_mode = "hybrid"
        elif location.strip():
            detected_mode = "onsite"

    detected_type = employment_type
    if "intern" in title.lower() or "internship" in combined:
        detected_type = "internship"
    elif "contract" in combined or "freelance" in combined:
        detected_type = "contract"

    exp_level = "entry"
    if detected_type == "internship" or "intern" in title.lower():
        exp_level = "student"
    elif fresher_friendly:
        exp_level = "fresher"
    elif any(k in title.lower() for k in ("senior", "staff", "lead", "principal")):
        exp_level = "senior"
    elif any(m for m in _EXP_RANGE_RE.finditer(description) if int(m.group(1)) >= 3):
        exp_level = "mid"

    return india_friendly, fresher_friendly, detected_mode, detected_type, exp_level


def _extract_explicit_salary(jd_text: str) -> str:
    for line in jd_text.splitlines():
        if not any(
            cue in line.lower()
            for cue in ("salary", "compensation", "ctc", "stipend", "pay", "lpa", "₹", "$", "inr")
        ):
            continue
        for pat in _SALARY_PATTERNS:
            match = pat.search(line)
            if match:
                return line.strip()[:220]
    for pat in _SALARY_PATTERNS:
        match = pat.search(jd_text)
        if match:
            return match.group(0).strip()[:220]
    return "Not disclosed in posting"


def decode_jd_deterministic(
    *,
    title: str,
    location: str,
    description: str,
    employment_type: str = "full_time",
    work_mode: str = "unknown",
) -> DeterministicJDDecode:
    """Deterministically decode JD into requirements, eligibility, salary, terms, and topics."""
    req_skills, pref_skills, _, _ = _split_jd_requirements(description)
    low = description.lower()

    exp_min: int | None = None
    exp_max: int | None = None
    exp_match = _EXP_RANGE_RE.search(description)
    if exp_match:
        exp_min = int(exp_match.group(1))
        exp_max = int(exp_match.group(2)) if exp_match.group(2) else None

    india_ok, fresher_ok, det_mode, det_type, exp_level = infer_job_classification(
        title=title,
        location=location,
        description=description,
        employment_type=employment_type,
        work_mode=work_mode,
    )

    edu_reqs: list[str] = []
    for cue, label in _EDU_CUES:
        if cue in low and label not in edu_reqs:
            edu_reqs.append(label)

    eligibility_parts: list[str] = []
    if fresher_ok or exp_level in ("student", "fresher"):
        eligibility_parts.append(
            "Suitable for students, freshers, or 0–1 yr experience candidates."
        )
    elif exp_min is not None:
        range_str = f"{exp_min}–{exp_max}" if exp_max else f"{exp_min}+"
        eligibility_parts.append(f"Requests {range_str} years of relevant experience.")
    else:
        eligibility_parts.append(
            "No strict year threshold specified; check required skills overlap."
        )
    if india_ok:
        eligibility_parts.append("India / APAC compatible.")
    if edu_reqs:
        eligibility_parts.append(edu_reqs[0])

    # Responsibilities: action-oriented bullet lines in JD
    responsibilities: list[str] = []
    for line in description.splitlines():
        stripped = line.strip()
        if stripped.startswith(("-", "•", "*")) and len(stripped) > 15:
            clean = stripped.lstrip("-•* ").strip()[:220]
            if clean not in responsibilities:
                responsibilities.append(clean)
        if len(responsibilities) >= 8:
            break

    # Terminology explanations
    terms: list[TerminologyExplanation] = []
    for term_label, (cue, plain) in _TERMINOLOGY_GLOSSARY.items():
        if _match_alias(low, cue) or term_label in req_skills or term_label in pref_skills:
            quote = ""
            for line in description.splitlines():
                if cue in line.lower() or term_label.lower() in line.lower():
                    quote = line.strip()[:150]
                    break
            terms.append(
                TerminologyExplanation(term=term_label, plain_english=plain, evidence_quote=quote)
            )

    # Interview preparation topics derived strictly from JD requirements
    topics: list[str] = []
    for skill in (req_skills + pref_skills)[:6]:
        if any(_match_alias(low, a) for a in _SKILL_CATALOG.get(skill, (skill.lower(),))):
            topics.append(f"{skill} practical fundamentals & production trade-offs")
    if "system design" in low or "scalable" in low or "distributed" in low:
        topics.append("API & distributed system design fundamentals")
    if "sql" in low or "database" in low or "postgres" in low:
        topics.append("Database indexing, transactions & query optimization")
    if not topics:
        topics.append(f"Core problem-solving & project deep dive for {title}")

    red_flags: list[str] = []
    for cue, msg in _RED_FLAG_RULES:
        if cue in low:
            red_flags.append(msg)

    return DeterministicJDDecode(
        required_skills=req_skills,
        preferred_skills=pref_skills,
        experience_years_min=exp_min,
        experience_years_max=exp_max,
        seniority_label=exp_level,
        eligibility_summary=" ".join(eligibility_parts)[:480],
        education_requirements=edu_reqs,
        salary_info=_extract_explicit_salary(description),
        responsibilities=responsibilities,
        terminology_explained=terms[:8],
        interview_topics=topics[:8],
        red_flags=red_flags,
        is_india_friendly=india_ok,
        is_fresher_friendly=fresher_ok,
        detected_work_mode=det_mode,
        detected_employment_type=det_type,
    )
