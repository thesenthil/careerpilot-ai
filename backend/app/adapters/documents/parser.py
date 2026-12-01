"""Secure PDF/DOCX validation, text extraction, and deterministic resume parsing."""

import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import docx
import pymupdf

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_DOCX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024
MAX_EXTRACTED_CHARS = 60_000

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?prior\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt\s*:", re.IGNORECASE),
    re.compile(r"<\s*/?\s*system\s*>", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
]

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]?\d{4}")
_LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", re.IGNORECASE)
_GITHUB_RE = re.compile(r"https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+/?", re.IGNORECASE)
_URL_RE = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(19\d{2}|20[0-3]\d)\b")
_GPA_RE = re.compile(r"\b(?:GPA|CGPA)\s*[:\-]?\s*(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?)", re.I)

_SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "profile", "objective", "about me"),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "technologies",
        "tech stack",
        "soft skills",
    ),
    "experience": (
        "experience",
        "work experience",
        "employment",
        "professional experience",
        "internships",
        "internship experience",
    ),
    "projects": ("projects", "personal projects", "academic projects", "key projects"),
    "education": ("education", "academic background", "qualifications"),
    "certifications": ("certifications", "licenses", "certificates", "credentials"),
    "achievements": ("achievements", "awards", "honors", "accomplishments"),
    "languages": ("languages", "spoken languages"),
}


class DocumentValidationError(ValueError):
    """Raised when an uploaded file fails security, type, or integrity checks."""


@dataclass
class ExtractedDocument:
    """Result of validating and extracting text from an uploaded resume."""

    extension: str
    page_count: int
    raw_text: str
    warnings: list[str] = field(default_factory=list)
    injection_signals: list[str] = field(default_factory=list)


def sanitize_untrusted_text(text: str) -> str:
    """Normalize line endings and remove non-printable control characters."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    return cleaned.strip()


def detect_injection_signals(text: str) -> list[str]:
    """Flag potential prompt-injection phrases inside uploaded documents."""
    signals: list[str] = []
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            signals.append(f"Detected suspicious instruction pattern: {pattern.pattern}")
    return signals


def validate_and_extract_resume(
    *, filename: str, raw_bytes: bytes, max_bytes: int
) -> ExtractedDocument:
    """Validate extension, size, magic bytes, and extract plain text safely."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            "Unsupported file type. Only .pdf and .docx resumes are allowed."
        )

    if not raw_bytes:
        raise DocumentValidationError("Uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        raise DocumentValidationError(
            f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB."
        )

    warnings: list[str] = []

    if ext == ".pdf":
        if not raw_bytes.startswith(b"%PDF-"):
            raise DocumentValidationError(
                "Invalid PDF signature. File may be corrupted or spoofed."
            )
        try:
            with pymupdf.open(  # type: ignore[no-untyped-call]
                stream=raw_bytes, filetype="pdf"
            ) as doc:
                if doc.needs_pass:
                    raise DocumentValidationError(
                        "Encrypted/password-protected PDFs are unsupported."
                    )
                page_count = len(doc)
                pages_text = [page.get_text("text") for page in doc]
        except DocumentValidationError:
            raise
        except Exception as exc:
            raise DocumentValidationError("Unable to parse PDF structure safely.") from exc
        extracted = sanitize_untrusted_text("\n".join(pages_text))
        if not extracted:
            warnings.append(
                "No selectable text layer detected (file may be a scanned image PDF). "
                "Please edit or fill fields manually."
            )
    else:
        if not raw_bytes.startswith(b"PK\x03\x04"):
            raise DocumentValidationError(
                "Invalid DOCX signature. File is not a valid OOXML archive."
            )
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                infos = zf.infolist()
                total_uncompressed = sum(info.file_size for info in infos)
                if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise DocumentValidationError("DOCX archive exceeds safe decompression limits.")
                names = {info.filename for info in infos}
                if "word/document.xml" not in names:
                    raise DocumentValidationError("Invalid DOCX: missing word/document.xml.")
                if any(name.lower().endswith("vbaproject.bin") for name in names):
                    raise DocumentValidationError(
                        "Macro-enabled documents are rejected for safety."
                    )
            word_doc = docx.Document(io.BytesIO(raw_bytes))
            parts: list[str] = [p.text for p in word_doc.paragraphs if p.text.strip()]
            for table in word_doc.tables:
                for row in table.rows:
                    row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_cells:
                        parts.append(" | ".join(row_cells))
            page_count = max(1, len(parts) // 35 + 1)
            extracted = sanitize_untrusted_text("\n".join(parts))
        except DocumentValidationError:
            raise
        except Exception as exc:
            raise DocumentValidationError("Unable to parse DOCX file safely.") from exc
        if not extracted:
            warnings.append("DOCX contained no readable text paragraphs.")

    if len(extracted) > MAX_EXTRACTED_CHARS:
        extracted = extracted[:MAX_EXTRACTED_CHARS]
        warnings.append(f"Extracted text truncated to {MAX_EXTRACTED_CHARS} characters.")

    signals = detect_injection_signals(extracted)
    if signals:
        warnings.append(
            "Potential prompt-injection phrasing detected in document; "
            "all content is treated strictly as untrusted data."
        )

    return ExtractedDocument(
        extension=ext,
        page_count=page_count,
        raw_text=extracted,
        warnings=warnings,
        injection_signals=signals,
    )


def _match_heading(line: str) -> str | None:
    normalized = re.sub(r"[:|\-_=]+$", "", line.strip()).strip().lower()
    if len(normalized) > 45:
        return None
    for section, aliases in _SECTION_ALIASES.items():
        if normalized in aliases:
            return section
    return None


def _split_bullets(lines: list[str]) -> str:
    formatted: list[str] = []
    for raw in lines:
        cleaned = re.sub(r"^[\u2022•\-\*\u2013]+\s*", "", raw.strip())
        if cleaned:
            formatted.append(f"- {cleaned}")
    return "\n".join(formatted)


def parse_resume_text(raw_text: str) -> dict[str, Any]:
    """Deterministically extract structured resume sections without inventing missing data."""
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    email_match = _EMAIL_RE.search(raw_text)
    phone_match = _PHONE_RE.search(raw_text)
    linkedin_match = _LINKEDIN_RE.search(raw_text)
    github_match = _GITHUB_RE.search(raw_text)

    portfolio_url = ""
    for url_match in _URL_RE.findall(raw_text):
        lower_url = url_match.lower()
        if "linkedin.com" not in lower_url and "github.com" not in lower_url:
            portfolio_url = url_match.rstrip(".,;)")
            break

    full_name = ""
    if lines and "@" not in lines[0] and "http" not in lines[0].lower() and len(lines[0]) <= 60:
        if not _match_heading(lines[0]):
            full_name = lines[0]

    sections: dict[str, list[str]] = {key: [] for key in _SECTION_ALIASES}
    current_section: str | None = None
    for line in lines:
        heading = _match_heading(line)
        if heading:
            current_section = heading
            continue
        if current_section:
            sections[current_section].append(line)

    # Skills parsing
    raw_skill_tokens: list[str] = []
    for sline in sections["skills"]:
        cleaned = re.sub(r"^[A-Za-z\s/]+:\s*", "", sline)
        for token in re.split(r"[,|•;/]+", cleaned):
            tok = token.strip()
            if 1 <= len(tok) <= 45:
                raw_skill_tokens.append(tok)
    deduped_skills = list(dict.fromkeys(raw_skill_tokens))[:40]

    # Experiences parsing (grouped conservatively by header lines vs bullet lines)
    experiences: list[dict[str, Any]] = []
    exp_block: list[str] = []
    for line in sections["experience"]:
        is_bullet = line.startswith(("•", "-", "*"))
        if not is_bullet and exp_block and any(b.startswith(("•", "-", "*")) for b in exp_block):
            experiences.append(_build_experience_entry(exp_block))
            exp_block = [line]
        else:
            exp_block.append(line)
    if exp_block:
        experiences.append(_build_experience_entry(exp_block))

    # Projects parsing
    projects: list[dict[str, Any]] = []
    proj_block: list[str] = []
    for line in sections["projects"]:
        is_bullet = line.startswith(("•", "-", "*"))
        if not is_bullet and proj_block and any(b.startswith(("•", "-", "*")) for b in proj_block):
            projects.append(_build_project_entry(proj_block))
            proj_block = [line]
        else:
            proj_block.append(line)
    if proj_block:
        projects.append(_build_project_entry(proj_block))

    # Education parsing
    educations: list[dict[str, Any]] = []
    if sections["education"]:
        edu_text = "\n".join(sections["education"])
        years = [int(y) for y in _YEAR_RE.findall(edu_text)]
        gpa_match = _GPA_RE.search(edu_text)
        educations.append(
            {
                "institution": sections["education"][0][:200],
                "degree": sections["education"][1][:160] if len(sections["education"]) > 1 else "",
                "field_of_study": "",
                "end_year": max(years) if years else None,
                "gpa": gpa_match.group(1) if gpa_match else "",
            }
        )

    # Certifications, achievements, languages
    certifications = [
        {"name": line[:200], "issuer": ""} for line in sections["certifications"][:10]
    ]
    achievements = [
        {
            "title": re.sub(r"^[•\-\*]+\s*", "", line)[:200],
            "issuer_or_context": "",
            "date_label": "",
        }
        for line in sections["achievements"][:10]
    ]
    languages: list[dict[str, str]] = []
    for line in sections["languages"]:
        for tok in re.split(r"[,|•;/]+", line):
            clean_tok = tok.strip()
            if clean_tok and len(clean_tok) <= 40:
                languages.append({"name": clean_tok, "proficiency": "Professional"})

    return {
        "contact": {
            "full_name": full_name,
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0).strip() if phone_match else "",
            "location": "",
            "linkedin_url": linkedin_match.group(0) if linkedin_match else "",
            "github_url": github_match.group(0) if github_match else "",
            "portfolio_url": portfolio_url,
            "website_url": "",
        },
        "summary": " ".join(sections["summary"])[:2000],
        "skills": [
            {"name": name, "skill_type": "technical", "category": "Imported"}
            for name in deduped_skills
        ],
        "experiences": experiences[:10],
        "projects": projects[:10],
        "educations": educations[:5],
        "certifications": certifications,
        "achievements": achievements,
        "languages": languages[:10],
    }


def _build_experience_entry(block: list[str]) -> dict[str, Any]:
    header = block[0]
    bullets = _split_bullets(block[1:])
    parts = [p.strip() for p in re.split(r"\s+[@|–—-]\s+|\s+at\s+", header, maxsplit=1)]
    role = parts[0][:160]
    company = parts[1][:160] if len(parts) > 1 else ""
    is_intern = "intern" in header.lower()
    return {
        "role": role,
        "company": company,
        "entry_type": "internship" if is_intern else "full_time",
        "is_internship": is_intern,
        "bullets_md": bullets,
    }


def _build_project_entry(block: list[str]) -> dict[str, Any]:
    header = block[0]
    bullets = _split_bullets(block[1:])
    parts = [p.strip() for p in header.split("|", maxsplit=1)]
    tech_stack = [t.strip() for t in parts[1].split(",") if t.strip()] if len(parts) > 1 else []
    return {
        "name": parts[0][:160],
        "url": "",
        "tech_stack": tech_stack[:12],
        "bullets_md": bullets,
    }
