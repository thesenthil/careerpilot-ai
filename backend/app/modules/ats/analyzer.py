"""Deterministic evidence-backed ATS resume analyzer engine."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.modules.ats.schemas import (
    ATSCategoryScores,
    ATSEvidenceCitation,
    ATSPrioritizedAction,
    ATSReportPayload,
    ATSWeakBulletFinding,
)
from app.modules.resume.schemas import ParsedResumeDraft, ResumeContent

_STRONG_ACTION_VERBS = {
    "architected",
    "automated",
    "built",
    "collaborated",
    "created",
    "decreased",
    "delivered",
    "designed",
    "developed",
    "engineered",
    "established",
    "executed",
    "expanded",
    "implemented",
    "improved",
    "increased",
    "launched",
    "led",
    "migrated",
    "optimized",
    "orchestrated",
    "reduced",
    "refactored",
    "scaled",
    "shipped",
    "spearheaded",
    "streamlined",
    "tested",
}

_WEAK_OPENERS = (
    "responsible for",
    "worked on",
    "helped with",
    "assisted in",
    "tasked with",
    "did ",
    "was part of",
)

# Canonical skill label -> alias patterns
_SKILL_CATALOG: dict[str, tuple[str, ...]] = {
    "Python": ("python", "py"),
    "TypeScript": ("typescript", "ts"),
    "JavaScript": ("javascript", "js", "ecmascript"),
    "Java": ("java",),
    "Go": ("golang", "go "),
    "Rust": ("rust",),
    "C++": ("c++", "cpp"),
    "SQL": ("sql",),
    "FastAPI": ("fastapi",),
    "Django": ("django",),
    "Flask": ("flask",),
    "React": ("react", "reactjs", "react.js"),
    "Next.js": ("next.js", "nextjs"),
    "Node.js": ("node.js", "nodejs"),
    "Tailwind CSS": ("tailwind", "tailwindcss"),
    "PostgreSQL": ("postgresql", "postgres", "pgvector"),
    "MySQL": ("mysql",),
    "MongoDB": ("mongodb", "mongo"),
    "Redis": ("redis",),
    "Docker": ("docker", "dockerfile", "containers"),
    "Kubernetes": ("kubernetes", "k8s"),
    "AWS": ("aws", "amazon web services", "ec2", "s3", "lambda"),
    "GCP": ("gcp", "google cloud", "cloud run"),
    "Azure": ("azure",),
    "CI/CD": ("ci/cd", "github actions", "gitlab ci", "jenkins"),
    "REST APIs": ("rest api", "restful", "openapi"),
    "GraphQL": ("graphql",),
    "Microservices": ("microservices", "distributed systems"),
    "PyTest": ("pytest",),
    "Playwright": ("playwright",),
    "Git": ("git", "github"),
    "Linux": ("linux", "bash"),
    "Machine Learning": ("machine learning", "scikit-learn", "pytorch", "tensorflow"),
    "LLM / AI": ("llm", "generative ai", "gemini", "openai", "rag"),
}

_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "you",
    "will",
    "are",
    "our",
    "this",
    "that",
    "have",
    "has",
    "from",
    "your",
    "work",
    "team",
    "role",
    "skills",
    "experience",
    "required",
    "preferred",
    "years",
    "using",
    "build",
    "strong",
    "ability",
    "about",
    "must",
    "plus",
    "good",
    "engineering",
    "software",
    "developer",
}

_METRIC_RE = re.compile(r"(\d+%|\$\d+|\d+x|\d+\s*(?:ms|s|users|requests|rps|k|m|b)\b)", re.I)
_YEAR_REQ_RE = re.compile(r"(\d+)\+?\s*(?:years?|yrs?)", re.I)


@dataclass(frozen=True)
class NormalizedResumeCorpus:
    """Unified resume view across saved ResumeContent or uploaded document drafts."""

    full_text: str
    section_texts: dict[str, str]
    skills: list[str]
    bullets: list[tuple[str, str]]  # (location_label, bullet_text)
    has_email: bool
    has_phone_or_link: bool
    education_lines: list[str]
    experience_count: int
    project_count: int
    extractor_warnings: list[str]
    source_content: ResumeContent | None = None
    section_order: list[str] | None = None


def corpus_from_resume_content(
    content: ResumeContent,
    section_order: list[str] | None = None,
) -> NormalizedResumeCorpus:
    skills = [*content.technical_skills, *content.soft_skills]
    exp_lines: list[str] = []
    bullets: list[tuple[str, str]] = []
    for exp in content.experiences:
        header = f"{exp.role} {exp.company} {exp.date_range}".strip()
        exp_lines.append(header)
        for b in exp.bullets:
            if b.strip():
                bullets.append((f"Experience ({exp.role or exp.company or 'Role'})", b.strip()))
                exp_lines.append(b.strip())

    proj_lines: list[str] = []
    for proj in content.projects:
        proj_lines.append(f"{proj.name} {' '.join(proj.tech_stack)}".strip())
        for b in proj.bullets:
            if b.strip():
                bullets.append((f"Project ({proj.name or 'Project'})", b.strip()))
                proj_lines.append(b.strip())

    edu_lines = [
        f"{e.degree} {e.field_of_study} {e.institution} {e.year} {e.gpa}".strip()
        for e in content.educations
    ]
    cert_text = " ".join(f"{c.name} {c.issuer}" for c in content.certifications)
    ach_text = " ".join(f"{a.title} {a.context}" for a in content.achievements)

    section_texts = {
        "summary": f"{content.headline} {content.summary}".strip(),
        "skills": ", ".join(skills),
        "experience": "\n".join(exp_lines),
        "projects": "\n".join(proj_lines),
        "education": "\n".join(edu_lines),
        "certifications": cert_text.strip(),
        "achievements": ach_text.strip(),
    }
    full_text = "\n".join(v for v in section_texts.values() if v)
    c = content.contact
    return NormalizedResumeCorpus(
        full_text=full_text,
        section_texts=section_texts,
        skills=skills,
        bullets=bullets,
        has_email=bool(c.email.strip()),
        has_phone_or_link=bool(
            c.phone.strip() or c.linkedin_url.strip() or c.github_url.strip() or c.portfolio_url
        ),
        education_lines=[line for line in edu_lines if line],
        experience_count=len(content.experiences),
        project_count=len(content.projects),
        extractor_warnings=[],
        source_content=content,
        section_order=section_order,
    )


def corpus_from_uploaded_draft(
    *,
    raw_text: str,
    draft: ParsedResumeDraft,
    warnings: list[str],
) -> NormalizedResumeCorpus:
    skills = [s.name for s in draft.skills]
    bullets: list[tuple[str, str]] = []
    for exp in draft.experiences:
        for line in exp.bullets_md.splitlines():
            clean = line.lstrip("-•* ").strip()
            if clean:
                bullets.append((f"Experience ({exp.role or exp.company or 'Role'})", clean))
    for proj in draft.projects:
        for line in proj.bullets_md.splitlines():
            clean = line.lstrip("-•* ").strip()
            if clean:
                bullets.append((f"Project ({proj.name or 'Project'})", clean))

    if not bullets:
        for line in raw_text.splitlines():
            stripped = line.strip()
            if stripped.startswith(("-", "•", "*")) and len(stripped) > 12:
                bullets.append(("Uploaded Resume", stripped.lstrip("-•* ").strip()))

    edu_lines = [
        f"{e.degree} {e.field_of_study} {e.institution} {e.end_year or ''} {e.gpa}".strip()
        for e in draft.educations
    ]
    section_texts = {
        "summary": draft.summary,
        "skills": ", ".join(skills),
        "experience": "\n".join(f"{e.role} {e.company} {e.bullets_md}" for e in draft.experiences),
        "projects": "\n".join(
            f"{p.name} {' '.join(p.tech_stack)} {p.bullets_md}" for p in draft.projects
        ),
        "education": "\n".join(edu_lines),
        "full_raw": raw_text,
    }
    contact = draft.contact or {}
    return NormalizedResumeCorpus(
        full_text=raw_text or "\n".join(section_texts.values()),
        section_texts=section_texts,
        skills=skills,
        bullets=bullets,
        has_email=bool(contact.get("email") or "@" in raw_text),
        has_phone_or_link=bool(
            contact.get("phone")
            or contact.get("linkedin_url")
            or contact.get("github_url")
            or "github.com" in raw_text.lower()
            or "linkedin.com" in raw_text.lower()
        ),
        education_lines=[line for line in edu_lines if line],
        experience_count=len(draft.experiences),
        project_count=len(draft.projects),
        extractor_warnings=list(warnings),
    )


def _match_alias(text_lower: str, alias: str) -> bool:
    if len(alias) <= 3 or any(ch in alias for ch in "+.#/"):
        pattern = rf"(?<![a-z0-9]){re.escape(alias.strip())}(?![a-z0-9])"
        return bool(re.search(pattern, text_lower))
    return alias.strip() in text_lower


def _split_jd_requirements(jd_text: str) -> tuple[list[str], list[str], str, str]:
    """Return (required_block, preferred_block) and skill lists found in each."""
    req_lines: list[str] = []
    pref_lines: list[str] = []
    in_preferred = False
    for raw_line in jd_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        low = line.lower()
        if any(
            cue in low
            for cue in ("preferred", "nice to have", "bonus", "good to have", "optional")
        ):
            in_preferred = True
        elif any(
            cue in low
            for cue in ("required", "minimum qualifications", "must have", "responsibilities")
        ):
            in_preferred = False
        if in_preferred:
            pref_lines.append(line)
        else:
            req_lines.append(line)

    req_text = "\n".join(req_lines).lower()
    pref_text = "\n".join(pref_lines).lower()
    req_skills: list[str] = []
    pref_skills: list[str] = []

    for label, aliases in _SKILL_CATALOG.items():
        in_req = any(_match_alias(req_text, a) for a in aliases)
        in_pref = any(_match_alias(pref_text, a) for a in aliases)
        if in_req:
            req_skills.append(label)
        elif in_pref:
            pref_skills.append(label)

    return req_skills, pref_skills, req_text, pref_text


def _find_evidence(
    corpus: NormalizedResumeCorpus, label: str
) -> tuple[str, str]:
    aliases = _SKILL_CATALOG.get(label, (label.lower(),))
    for sec_name, sec_text in corpus.section_texts.items():
        if not sec_text:
            continue
        low = sec_text.lower()
        for alias in aliases:
            if _match_alias(low, alias):
                for line in sec_text.splitlines():
                    if _match_alias(line.lower(), alias):
                        return sec_name.title(), line.strip()[:160]
                return sec_name.title(), sec_text.strip()[:160]
    if any(_match_alias(corpus.full_text.lower(), a) for a in aliases):
        return "Full Text", f"Matched {label} in resume body."
    return "", ""


def _find_jd_excerpt(jd_text: str, term: str) -> str:
    aliases = _SKILL_CATALOG.get(term, (term.lower(),))
    for line in jd_text.splitlines():
        low = line.lower()
        if any(_match_alias(low, a) for a in aliases):
            return line.strip()[:160]
    return ""


def _extract_jd_keywords(jd_text: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", jd_text.lower())
    counts: dict[str, int] = {}
    for tok in tokens:
        clean = tok.strip(".,;:()")
        if len(clean) < 3 or clean in _STOPWORDS:
            continue
        counts[clean] = counts.get(clean, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [word for word, _ in ranked[:18]]


def _score_experience(corpus: NormalizedResumeCorpus, jd_text: str) -> int:
    has_exp_text = len(corpus.section_texts.get("experience", "").strip()) > 30
    exp_count = corpus.experience_count
    year_matches = [int(m) for m in _YEAR_REQ_RE.findall(jd_text)]
    max_req_years = max(year_matches) if year_matches else 0
    is_fresher_jd = any(
        k in jd_text.lower() for k in ("intern", "fresher", "new grad", "entry level", "student")
    )
    if exp_count >= 2 and len(corpus.bullets) >= 4:
        base = 92
    elif exp_count >= 1 or has_exp_text:
        base = 76 if max_req_years <= 2 or is_fresher_jd else 64
    elif corpus.project_count >= 2 and is_fresher_jd:
        base = 78
    elif corpus.project_count >= 1:
        base = 52
    else:
        base = 25
    return max(0, min(100, base))


def _score_education(corpus: NormalizedResumeCorpus, jd_text: str) -> int:
    jd_low = jd_text.lower()
    asks_degree = any(
        k in jd_low for k in ("bachelor", "b.s", "b.tech", "computer science", "degree", "master")
    )
    edu_text = " ".join(corpus.education_lines).lower()
    cs_cues = ("computer science", "software", "engineering", "b.tech", "b.s", "m.s")
    if edu_text:
        if any(k in edu_text for k in cs_cues):
            return 95
        return 82
    return 40 if asks_degree else 75


@dataclass(frozen=True)
class DeterministicATSResult:
    overall_score: int
    category_scores: ATSCategoryScores
    matched_skills: list[str]
    missing_skills: list[str]
    payload: ATSReportPayload


def run_deterministic_ats_analysis(
    *,
    corpus: NormalizedResumeCorpus,
    job_title: str,
    job_description: str,
) -> DeterministicATSResult:
    """Score resume vs JD deterministically with citations and truth-guarded suggestions."""
    req_skills, pref_skills, _, _ = _split_jd_requirements(job_description)

    matched_req: list[str] = []
    missing_req: list[str] = []
    preferred_matched: list[str] = []
    preferred_missing: list[str] = []
    citations: list[ATSEvidenceCitation] = []

    for skill in req_skills:
        sec, snippet = _find_evidence(corpus, skill)
        jd_ex = _find_jd_excerpt(job_description, skill)
        if sec:
            matched_req.append(skill)
            citations.append(
                ATSEvidenceCitation(
                    requirement=skill,
                    requirement_type="required",
                    status="matched",
                    resume_section=sec,
                    evidence_snippet=snippet,
                    jd_excerpt=jd_ex,
                )
            )
        else:
            missing_req.append(skill)
            citations.append(
                ATSEvidenceCitation(
                    requirement=skill,
                    requirement_type="required",
                    status="missing",
                    resume_section="",
                    evidence_snippet="No supporting mention found in resume.",
                    jd_excerpt=jd_ex,
                )
            )

    for skill in pref_skills:
        sec, snippet = _find_evidence(corpus, skill)
        jd_ex = _find_jd_excerpt(job_description, skill)
        if sec:
            preferred_matched.append(skill)
            citations.append(
                ATSEvidenceCitation(
                    requirement=skill,
                    requirement_type="preferred",
                    status="matched",
                    resume_section=sec,
                    evidence_snippet=snippet,
                    jd_excerpt=jd_ex,
                )
            )
        else:
            preferred_missing.append(skill)
            citations.append(
                ATSEvidenceCitation(
                    requirement=skill,
                    requirement_type="preferred",
                    status="missing",
                    resume_section="",
                    evidence_snippet="Preferred skill not evidenced yet.",
                    jd_excerpt=jd_ex,
                )
            )

    if req_skills:
        req_score = round((len(matched_req) / len(req_skills)) * 100)
    else:
        req_score = 80 if corpus.skills else 40
    pref_score = round((len(preferred_matched) / len(pref_skills)) * 100) if pref_skills else 85

    # Keyword relevance
    jd_keywords = _extract_jd_keywords(job_description)
    full_low = corpus.full_text.lower()
    kw_matches = [k for k in jd_keywords if _match_alias(full_low, k)]
    kw_missing = [k for k in jd_keywords if k not in kw_matches][:10]
    kw_score = round((len(kw_matches) / len(jd_keywords)) * 100) if jd_keywords else 75

    exp_score = _score_experience(corpus, job_description)
    edu_score = _score_education(corpus, job_description)

    # Project relevance
    proj_text = corpus.section_texts.get("projects", "").lower()
    proj_hits = sum(
        1
        for s in (req_skills + pref_skills)
        if any(_match_alias(proj_text, a) for a in _SKILL_CATALOG.get(s, (s.lower(),)))
    )
    if corpus.project_count >= 2:
        proj_score = min(100, 68 + proj_hits * 10)
    elif corpus.project_count == 1:
        proj_score = min(92, 55 + proj_hits * 12)
    else:
        proj_score = 35

    # Structure completeness
    structure_checks: list[str] = []
    missing_info: list[str] = []
    struct_points = 0
    if corpus.has_email:
        struct_points += 20
        structure_checks.append("Email address present")
    else:
        missing_info.append("Missing email address in contact header")
    if corpus.has_phone_or_link:
        struct_points += 20
        structure_checks.append("Phone or professional profile link (GitHub/LinkedIn) present")
    else:
        missing_info.append("Add phone number or GitHub/LinkedIn profile link")
    if len(corpus.section_texts.get("summary", "")) >= 30:
        struct_points += 20
        structure_checks.append("Professional summary included")
    else:
        missing_info.append("Professional summary missing or under 30 characters")
    if len(corpus.skills) >= 3:
        struct_points += 20
        structure_checks.append(f"Skills section populated ({len(corpus.skills)} skills)")
    else:
        missing_info.append("List at least 3 verified technical skills in Skills section")
    if corpus.experience_count > 0 or corpus.project_count > 0:
        struct_points += 20
        structure_checks.append("Experience or Projects section populated")
    else:
        missing_info.append("Add experience, internship, or project entries with concrete outcomes")

    # Formatting & warnings
    formatting_issues = list(corpus.extractor_warnings)
    word_count = len(re.findall(r"\S+", corpus.full_text))
    if word_count < 110:
        formatting_issues.append(
            f"Resume text is sparse ({word_count} words); ATS parsers prefer 250–750 words."
        )
    elif word_count > 1250:
        formatting_issues.append(
            f"Resume is long ({word_count} words); trim older details for scannability."
        )
    formatting_score = max(35, 100 - len(formatting_issues) * 18)

    # Bullet strength & weak bullets
    weak_bullets: list[ATSWeakBulletFinding] = []
    strong_count = 0
    quantified_count = 0
    for loc, bullet in corpus.bullets[:25]:
        words = bullet.split()
        first_word = re.sub(r"[^a-z]", "", words[0].lower()) if words else ""
        has_metric = bool(_METRIC_RE.search(bullet))
        low = bullet.lower()
        is_weak_opener = any(low.startswith(op) for op in _WEAK_OPENERS)
        is_strong_verb = first_word in _STRONG_ACTION_VERBS
        if is_strong_verb and not is_weak_opener:
            strong_count += 1
        if has_metric:
            quantified_count += 1
        if is_weak_opener or (not has_metric and not is_strong_verb) or len(words) < 6:
            reason = (
                "Starts with a passive phrase."
                if is_weak_opener
                else "Lacks a strong action verb or measurable scope."
            )
            weak_bullets.append(
                ATSWeakBulletFinding(
                    location=loc,
                    bullet_text=bullet[:220],
                    reason=reason,
                    suggestion=(
                        "Start with a strong verb (e.g., Built, Engineered, Reduced) and add real "
                        "scope or outcome numbers where verified."
                    ),
                )
            )

    if corpus.bullets:
        verb_ratio = strong_count / len(corpus.bullets)
        metric_ratio = quantified_count / len(corpus.bullets)
        bullet_score = round(min(100, 35 + verb_ratio * 35 + metric_ratio * 30))
    else:
        bullet_score = 30

    # Readability
    avg_words_per_bullet = (
        round(sum(len(b.split()) for _, b in corpus.bullets) / len(corpus.bullets), 1)
        if corpus.bullets
        else 0.0
    )
    if 8 <= avg_words_per_bullet <= 26:
        readability_score = 90
    elif avg_words_per_bullet > 0:
        readability_score = 72
    else:
        readability_score = 55
    readability_summary = (
        f"{word_count} words · {len(corpus.bullets)} bullet points · "
        f"{quantified_count} quantified · avg {avg_words_per_bullet} words/bullet."
    )

    category_scores = ATSCategoryScores(
        required_skills=req_score,
        preferred_skills=pref_score,
        keyword_relevance=kw_score,
        experience_relevance=exp_score,
        education_requirements=edu_score,
        project_relevance=proj_score,
        structure=struct_points,
        formatting=formatting_score,
        bullet_strength=bullet_score,
        readability=readability_score,
    )

    overall = round(
        req_score * 0.28
        + exp_score * 0.16
        + kw_score * 0.14
        + proj_score * 0.10
        + bullet_score * 0.10
        + struct_points * 0.08
        + formatting_score * 0.06
        + edu_score * 0.04
        + pref_score * 0.02
        + readability_score * 0.02
    )
    overall = max(0, min(100, overall))

    # Truth-guarded prioritized action plan
    actions: list[ATSPrioritizedAction] = []
    if len(corpus.section_texts.get("summary", "")) < 45 and corpus.skills:
        top_skills = ", ".join(corpus.skills[:5])
        actions.append(
            ATSPrioritizedAction(
                id="strengthen-summary",
                priority="high",
                category="Structure",
                title="Add grounded targeted summary",
                description=(
                    f"Highlight your verified skills ({top_skills}) aligned to {job_title} "
                    "without claiming unverified JD technologies."
                ),
                apply_mode="summary",
                proposed_text=(
                    f"Software engineer targeting {job_title} roles with hands-on experience in "
                    f"{top_skills}."
                ),
            )
        )

    if missing_req:
        actions.append(
            ATSPrioritizedAction(
                id="address-missing-skills",
                priority="high",
                category="Skill Gaps",
                title=f"Address {len(missing_req)} missing required JD skill(s)",
                description=(
                    f"Missing from resume evidence: {', '.join(missing_req)}. Only add these "
                    "if you have real project or work experience with them."
                ),
                apply_mode="none",
            )
        )

    if weak_bullets:
        actions.append(
            ATSPrioritizedAction(
                id="strengthen-weak-bullets",
                priority="medium",
                category="Bullet Impact",
                title=f"Rewrite {len(weak_bullets)} weak/passive bullet(s)",
                description=(
                    "Lead with strong action verbs and attach real latency, throughput, scale, "
                    "or reliability numbers in the Resume Builder."
                ),
                apply_mode="none",
            )
        )

    if (
        corpus.experience_count == 0
        and corpus.project_count > 0
        and corpus.section_order
        and corpus.section_order.index("projects") > corpus.section_order.index("experience")
    ):
        actions.append(
            ATSPrioritizedAction(
                id="prioritize-projects-order",
                priority="medium",
                category="Ordering",
                title="Promote Projects & Skills above empty Experience",
                description="Reorder section layout to showcase verified technical projects first.",
                apply_mode="section_order",
                proposed_text="summary,skills,projects,education,experience",
            )
        )

    if missing_info:
        actions.append(
            ATSPrioritizedAction(
                id="complete-contact-sections",
                priority="low",
                category="Completeness",
                title="Complete missing contact / header fields",
                description="; ".join(missing_info[:3]),
                apply_mode="none",
            )
        )

    payload = ATSReportPayload(
        preferred_matched=preferred_matched,
        preferred_missing=preferred_missing,
        keyword_matches=kw_matches,
        keyword_missing=kw_missing,
        structure_checks=structure_checks,
        formatting_issues=formatting_issues,
        missing_info=missing_info,
        readability_summary=readability_summary,
        weak_bullets=weak_bullets[:8],
        evidence_citations=citations,
        prioritized_actions=actions,
    )
    return DeterministicATSResult(
        overall_score=overall,
        category_scores=category_scores,
        matched_skills=matched_req,
        missing_skills=missing_req,
        payload=payload,
    )
