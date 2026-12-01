"""Deterministic Copilot draft synthesizer and Truth-Guard hallucination detector."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.modules.applications.schemas import CopilotDocType, CopilotTone
from app.modules.ats.analyzer import _SKILL_CATALOG, _match_alias
from app.modules.jobs.decoder import decode_jd_deterministic
from app.modules.jobs.matcher import CandidateEvidenceBundle, _find_candidate_evidence
from app.modules.jobs.models import JobPosting
from app.modules.profile.models import Profile
from app.modules.resume.schemas import ResumeContent
from app.modules.resume.service import _introduces_unverified_numbers


@dataclass(frozen=True)
class DeterministicDraftResult:
    """Grounded application draft output before or instead of LLM refinement."""

    title: str
    subject_line: str
    body_text: str
    used_evidence_facts: list[str]
    missing_jd_requirements: list[str]
    truth_warnings: list[str]


def _extract_candidate_header(
    *, profile: Profile, resume_content: ResumeContent | None
) -> dict[str, str]:
    contact = profile.contact_json or {}
    full_name = ""
    email = ""
    phone = ""
    location = ""
    linkedin_url = ""
    github_url = ""
    portfolio_url = ""

    if resume_content is not None:
        full_name = resume_content.contact.full_name.strip()
        email = resume_content.contact.email.strip()
        phone = resume_content.contact.phone.strip()
        location = resume_content.contact.location.strip()
        linkedin_url = resume_content.contact.linkedin_url.strip()
        github_url = resume_content.contact.github_url.strip()
        portfolio_url = resume_content.contact.portfolio_url.strip()

    full_name = full_name or str(contact.get("full_name", "")).strip() or "Candidate"
    email = email or str(contact.get("email", "")).strip()
    phone = phone or str(contact.get("phone", "")).strip()
    location = location or str(contact.get("location", "")).strip()
    linkedin_url = linkedin_url or str(contact.get("linkedin_url", "")).strip()
    github_url = github_url or str(contact.get("github_url", "")).strip()
    portfolio_url = portfolio_url or str(contact.get("portfolio_url", "")).strip()

    return {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "location": location,
        "linkedin_url": linkedin_url,
        "github_url": github_url,
        "portfolio_url": portfolio_url,
    }


def extract_verified_evidence_facts(
    *,
    profile: Profile,
    resume_content: ResumeContent | None,
    bundle: CandidateEvidenceBundle,
    job: JobPosting | None,
) -> tuple[list[str], list[str], list[str]]:
    """Return (verified_facts, matched_jd_skills, missing_jd_requirements)."""
    facts: list[str] = []
    if profile.headline.strip():
        facts.append(f"Headline: {profile.headline.strip()}")
    for exp in profile.experiences[:4]:
        first_bullet = next(
            (ln.lstrip("-*• ").strip() for ln in exp.bullets_md.splitlines() if ln.strip()),
            "",
        )
        detail = f" — {first_bullet[:140]}" if first_bullet else ""
        facts.append(f"Experience ({exp.role} at {exp.company}){detail}")
    for proj in profile.projects[:4]:
        stack = ", ".join(proj.tech_stack[:5])
        stack_lbl = f" [{stack}]" if stack else ""
        facts.append(f"Project ({proj.name}{stack_lbl})")
    for edu in profile.educations[:2]:
        deg = " in ".join(p for p in (edu.degree, edu.field_of_study) if p.strip())
        facts.append(f"Education ({deg or 'Degree'} at {edu.institution})")

    if resume_content is not None and not facts:
        for rexp in resume_content.experiences[:3]:
            facts.append(f"Resume Experience ({rexp.role} at {rexp.company})")
        for rproj in resume_content.projects[:3]:
            facts.append(f"Resume Project ({rproj.name})")

    verified_skills = [s.name for s in profile.skills[:15]]
    if resume_content is not None:
        for s in resume_content.technical_skills[:15]:
            if s not in verified_skills:
                verified_skills.append(s)
    if verified_skills:
        facts.append(f"Verified Skills: {', '.join(verified_skills[:12])}")

    matched_jd: list[str] = []
    missing_jd: list[str] = []
    if job is not None:
        if job.decoding is not None:
            jd_req = list(job.decoding.required_skills)
            jd_pref = list(job.decoding.preferred_skills)
        else:
            det = decode_jd_deterministic(
                title=job.title,
                location=job.location,
                description=job.raw_description,
                employment_type=job.employment_type,
                work_mode=job.work_mode,
            )
            jd_req = det.required_skills
            jd_pref = det.preferred_skills
        for sk in jd_req + jd_pref:
            src, _ = _find_candidate_evidence(bundle, sk)
            if src:
                if sk not in matched_jd:
                    matched_jd.append(sk)
            elif sk not in missing_jd:
                missing_jd.append(sk)

    return facts[:12], matched_jd[:12], missing_jd[:12]


def run_copilot_truth_guard(
    *,
    subject_line: str,
    body_text: str,
    bundle: CandidateEvidenceBundle,
    job: JobPosting | None,
) -> list[str]:
    """Detect any unverified skill claims or unverified numeric metrics in a draft."""
    warnings: list[str] = []
    combined_lower = f"{subject_line}\n{body_text}".lower()

    # Check numbers introduced outside verified candidate evidence + role/year dates
    reference_corpus = bundle.corpus_text
    if job is not None:
        reference_corpus += f"\n{job.title}\n{job.company}\n{job.location}"
    extra_nums = _introduces_unverified_numbers(reference_corpus, body_text)
    filtered_nums = [
        n for n in extra_nums if n not in {"2024", "2025", "2026", "2027", "1", "2", "3"}
    ]
    if filtered_nums:
        warnings.append(
            "Truth Guard: Draft contains numeric figures not found in your verified "
            f"profile/resume ({', '.join(filtered_nums[:6])}). Confirm before sending."
        )

    # Check whether known catalog skills are claimed without verified evidence
    sentences = re.split(r"(?<=[.!?\n])\s+", combined_lower)
    gap_markers = ("learn", "ramping", "ramp up", "grow", "explore", "required", "gap", "eager")
    unverified_claimed: list[str] = []
    for canonical, aliases in _SKILL_CATALOG.items():
        src, _ = _find_candidate_evidence(bundle, canonical)
        if src:
            continue
        # Only flag if mentioned in a positive/non-gap sentence outside the job title
        role_title_low = job.title.lower() if job is not None else ""
        for sent in sentences:
            if any(_match_alias(sent, a) for a in aliases):
                if any(gm in sent for gm in gap_markers):
                    continue
                if role_title_low and any(_match_alias(role_title_low, a) for a in aliases):
                    continue
                if canonical not in unverified_claimed:
                    unverified_claimed.append(canonical)
                break

    if unverified_claimed:
        warnings.append(
            "Truth Guard: Draft mentions skill(s) absent from your verified profile/resume "
            f"({', '.join(unverified_claimed[:6])}). Remove or substantiate before sending."
        )

    return warnings


def _tone_greeting(tone: CopilotTone, recipient: str, company: str) -> str:
    target = recipient.strip() or (f"Hiring Team at {company}" if company else "Hiring Team")
    if tone == "warm":
        return f"Hi {target},"
    if tone == "concise":
        return f"Hello {target},"
    return f"Dear {target},"


def _tone_closing(tone: CopilotTone, full_name: str) -> str:
    if tone == "warm":
        return f"Warm regards,\n{full_name}"
    if tone == "concise":
        return f"Best,\n{full_name}"
    return f"Sincerely,\n{full_name}"


def generate_deterministic_copilot_draft(
    *,
    doc_type: CopilotDocType,
    tone: CopilotTone,
    profile: Profile,
    resume_content: ResumeContent | None,
    bundle: CandidateEvidenceBundle,
    job: JobPosting | None,
    target_role: str,
    company_name: str,
    recipient_name: str,
) -> DeterministicDraftResult:
    """Synthesize a tailored, strictly evidence-grounded draft across 6 formats."""
    header = _extract_candidate_header(profile=profile, resume_content=resume_content)
    facts, matched_skills, missing_skills = extract_verified_evidence_facts(
        profile=profile, resume_content=resume_content, bundle=bundle, job=job
    )

    role = target_role.strip() or (job.title if job else profile.headline) or "Software Engineer"
    company = company_name.strip() or (job.company if job else "") or "your engineering team"
    greeting = _tone_greeting(tone, recipient_name, company)
    closing = _tone_closing(tone, header["full_name"])

    matched_phrase = (
        ", ".join(matched_skills[:5])
        if matched_skills
        else ", ".join(s.name for s in profile.skills[:5]) or "software engineering fundamentals"
    )

    top_exp_line = ""
    if profile.experiences:
        exp = profile.experiences[0]
        top_exp_line = f"In my work as {exp.role} at {exp.company}"
        first_b = next(
            (ln.lstrip("-*• ").strip() for ln in exp.bullets_md.splitlines() if ln.strip()),
            "",
        )
        if first_b:
            tail = first_b[0].lower() + first_b[1:] if len(first_b) > 1 else first_b
            top_exp_line += f", I focused on {tail}"
        top_exp_line = top_exp_line.rstrip(".") + "."
    elif profile.projects:
        proj = profile.projects[0]
        stack = ", ".join(proj.tech_stack[:4])
        top_exp_line = (
            f"Through my project {proj.name} ({stack}), I built hands-on engineering depth."
        )
    else:
        top_exp_line = f"My background includes applied work with {matched_phrase}."

    second_evidence = ""
    if profile.projects and profile.experiences:
        proj = profile.projects[0]
        stack = ", ".join(proj.tech_stack[:4]) or matched_phrase
        second_evidence = (
            f"Additionally, in {proj.name} ({stack}), I delivered practical systems "
            "grounded in clean testing and maintainable design."
        )
    elif profile.educations:
        edu = profile.educations[0]
        deg = " in ".join(p for p in (edu.degree, edu.field_of_study) if p.strip())
        if deg:
            second_evidence = (
                f"My academic training ({deg} at {edu.institution}) reinforces these foundations."
            )

    gap_note = ""
    if missing_skills:
        gap_note = (
            f" While I am actively continuing to grow my hands-on depth with "
            f"{', '.join(missing_skills[:3])}, I bring proven fundamentals in {matched_phrase}."
        )

    links = [
        ln for ln in (header["linkedin_url"], header["github_url"], header["portfolio_url"]) if ln
    ]
    links_line = f"\nLinks: {' | '.join(links)}" if links else ""
    contact_footer = " | ".join(
        part for part in (header["email"], header["phone"], header["location"]) if part
    )
    signature = f"{closing}\n{contact_footer}{links_line}".strip()

    doc_title = f"{doc_type.replace('_', ' ').title()} — {role} ({company})"[:240]

    if doc_type == "cover_letter":
        subject_line = f"Cover Letter — {role} at {company}"[:240]
        intro_style = (
            f"I am excited to apply for the {role} role at {company}."
            if tone == "warm"
            else f"I am writing to express my strong interest in the {role} position at {company}."
        )
        body = (
            f"{greeting}\n\n"
            f"{intro_style} My verified hands-on experience in {matched_phrase} aligns directly "
            f"with the core technical priorities for this role.\n\n"
            f"{top_exp_line} {second_evidence}".strip()
            + f"\n\n{gap_note.strip() + ' ' if gap_note else ''}"
            + "I value transparent engineering collaboration, rigorous verification, and shipping "
            "reliable systems end to end. Thank you for reviewing my application — I would welcome "
            "an opportunity to discuss how I can contribute.\n\n"
            f"{signature}"
        )
    elif doc_type == "application_email":
        subject_line = f"Application: {role} — {header['full_name']}"[:240]
        body = (
            f"{greeting}\n\n"
            f"Please find attached my resume for the {role} opening at {company}.\n\n"
            f"{top_exp_line} My background centers on {matched_phrase}, and I am eager to "
            f"bring this foundation to your team.{gap_note}\n\n"
            f"Thank you for your time and consideration.\n\n{signature}"
        )
    elif doc_type == "recruiter_message":
        subject_line = f"{role} Inquiry — {header['full_name']}"[:240]
        body = (
            f"{greeting}\n\n"
            f"I recently came across the {role} opportunity at {company} and wanted to share a "
            f"brief note. {top_exp_line} My verified core stack includes {matched_phrase}.\n\n"
            "If you are currently reviewing candidates for this team, I would appreciate "
            f"connecting and sharing my resume.{links_line}\n\n{closing}"
        )
    elif doc_type == "linkedin_outreach":
        subject_line = f"Connecting re: {role} at {company}"[:240]
        body = (
            f"{greeting}\n\n"
            f"I noticed the {role} role at {company} and was drawn to the technical scope around "
            f"{matched_phrase}. {top_exp_line}\n\n"
            "Would love to connect and learn more about what your team is prioritizing.\n\n"
            f"{closing}"
        )
    elif doc_type == "referral_request":
        subject_line = f"Referral Inquiry: {role} at {company}"[:240]
        body = (
            f"{greeting}\n\n"
            f"Hope you are doing well. I am preparing an application for the {role} position at "
            f"{company} and noticed your work there. Given my verified experience with "
            f"{matched_phrase} ({top_exp_line.rstrip('.')}), would you be open to taking a quick "
            "look at my resume to see if you feel comfortable referring me?\n\n"
            f"No pressure at all — thank you either way!{links_line}\n\n{closing}"
        )
    else:  # follow_up_email
        subject_line = f"Following Up: {role} Application — {header['full_name']}"[:240]
        body = (
            f"{greeting}\n\n"
            f"I hope your week is going well. I wanted to kindly follow up on my application for "
            f"the {role} role at {company} and reiterate my enthusiasm for contributing with "
            f"{matched_phrase}.\n\n"
            "Please let me know if any additional portfolio samples would be helpful.\n\n"
            f"{signature}"
        )

    warnings = run_copilot_truth_guard(
        subject_line=subject_line, body_text=body, bundle=bundle, job=job
    )
    return DeterministicDraftResult(
        title=doc_title,
        subject_line=subject_line,
        body_text=body.strip(),
        used_evidence_facts=facts,
        missing_jd_requirements=missing_skills,
        truth_warnings=warnings,
    )
