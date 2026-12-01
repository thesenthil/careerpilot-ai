"""Pydantic schemas for uploaded resumes, resume builder content, templates, and AI assistance."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

TemplateId = Literal["professional", "modern_minimal", "student_fresher", "technical_dev"]

DEFAULT_SECTION_ORDER: list[str] = [
    "summary",
    "skills",
    "experience",
    "projects",
    "education",
    "certifications",
    "achievements",
    "languages",
]


class ParsedSkillDraft(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    skill_type: str = "technical"
    category: str = "Imported"


class ParsedExperienceDraft(BaseModel):
    role: str = Field(default="", max_length=160)
    company: str = Field(default="", max_length=160)
    entry_type: str = "full_time"
    is_internship: bool = False
    bullets_md: str = ""


class ParsedProjectDraft(BaseModel):
    name: str = Field(default="", max_length=160)
    url: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    bullets_md: str = ""


class ParsedEducationDraft(BaseModel):
    institution: str = Field(default="", max_length=200)
    degree: str = Field(default="", max_length=160)
    field_of_study: str = ""
    end_year: int | None = None
    gpa: str = ""


class ParsedResumeDraft(BaseModel):
    """Editable structured draft parsed from an uploaded PDF/DOCX."""

    contact: dict[str, str] = Field(default_factory=dict)
    summary: str = ""
    skills: list[ParsedSkillDraft] = Field(default_factory=list)
    experiences: list[ParsedExperienceDraft] = Field(default_factory=list)
    projects: list[ParsedProjectDraft] = Field(default_factory=list)
    educations: list[ParsedEducationDraft] = Field(default_factory=list)
    certifications: list[dict[str, str]] = Field(default_factory=list)
    achievements: list[dict[str, str]] = Field(default_factory=list)
    languages: list[dict[str, str]] = Field(default_factory=list)


class UploadedResumeOut(BaseModel):
    """Summary metadata for resume upload history."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    original_filename: str
    file_extension: str
    file_size_bytes: int
    page_count: int
    warnings_json: list[str]
    injection_flagged: bool
    parse_method: str
    created_at: datetime


class UploadedResumeDetailOut(UploadedResumeOut):
    """Full extracted text and editable draft for a user-owned upload."""

    extracted_text: str
    parsed_draft_json: dict[str, Any]


class UpdateParsedDraftRequest(BaseModel):
    """Save user edits to the parsed resume draft."""

    parsed_draft_json: ParsedResumeDraft


class ApplyDraftToProfileRequest(BaseModel):
    """Apply user-reviewed parsed draft fields into a target Profile."""

    profile_id: uuid.UUID
    merge_contact: bool = True
    merge_summary: bool = True
    merge_skills: bool = True
    merge_experiences: bool = True
    merge_projects: bool = True
    merge_educations: bool = True


# ─── Resume Builder Schemas (Phase 2D) ─────────────────────────────────────────


class ResumeContactContent(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""


class ResumeExperienceItem(BaseModel):
    role: str = ""
    company: str = ""
    location: str = ""
    date_range: str = ""
    entry_type: str = "full_time"
    bullets: list[str] = Field(default_factory=list)


class ResumeProjectItem(BaseModel):
    name: str = ""
    url: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class ResumeEducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field_of_study: str = ""
    year: str = ""
    gpa: str = ""


class ResumeCertificationItem(BaseModel):
    name: str = ""
    issuer: str = ""
    credential_id: str = ""


class ResumeAchievementItem(BaseModel):
    title: str = ""
    context: str = ""
    date_label: str = ""


class ResumeLanguageItem(BaseModel):
    name: str = ""
    proficiency: str = "Professional"


class ResumeContent(BaseModel):
    """Structured resume document payload shared across editor, preview, and exporters."""

    contact: ResumeContactContent = Field(default_factory=ResumeContactContent)
    headline: str = ""
    summary: str = ""
    technical_skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    experiences: list[ResumeExperienceItem] = Field(default_factory=list)
    projects: list[ResumeProjectItem] = Field(default_factory=list)
    educations: list[ResumeEducationItem] = Field(default_factory=list)
    certifications: list[ResumeCertificationItem] = Field(default_factory=list)
    achievements: list[ResumeAchievementItem] = Field(default_factory=list)
    languages: list[ResumeLanguageItem] = Field(default_factory=list)


class ResumeCreateRequest(BaseModel):
    """Create a resume from scratch, a Master Profile, or an uploaded resume."""

    title: str = Field(min_length=1, max_length=160)
    template_id: TemplateId = "professional"
    source_mode: Literal["blank", "profile", "upload"] = "blank"
    profile_id: uuid.UUID | None = None
    upload_id: uuid.UUID | None = None


class ResumeUpdateRequest(BaseModel):
    """Update resume title, template, section order, or content (used by autosave)."""

    title: str | None = Field(default=None, min_length=1, max_length=160)
    template_id: TemplateId | None = None
    section_order_json: list[str] | None = None
    content_json: ResumeContent | None = None


class ResumeSummaryOut(BaseModel):
    """Lightweight resume card DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    profile_id: uuid.UUID | None
    title: str
    template_id: str
    created_at: datetime
    updated_at: datetime


class ResumeDetailOut(ResumeSummaryOut):
    """Full resume DTO for the split-screen editor."""

    section_order_json: list[str]
    content_json: ResumeContent


class ResumeVersionCreateRequest(BaseModel):
    """Create an explicit snapshot version."""

    change_note: str = Field(default="Manual checkpoint", max_length=240)


class ResumeVersionOut(BaseModel):
    """Serialized immutable resume snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resume_id: uuid.UUID
    version_number: int
    template_id: str
    section_order_json: list[str]
    content_json: ResumeContent
    change_note: str
    created_at: datetime


class AISummaryRequest(BaseModel):
    target_role: str = Field(default="", max_length=120)


class AIBulletImproveRequest(BaseModel):
    bullets: list[str] = Field(min_length=1, max_length=12)
    target_role: str = Field(default="", max_length=120)


class AITailorResumeRequest(BaseModel):
    job_title: str = Field(default="", max_length=160)
    job_description: str = Field(min_length=20, max_length=15000)


class ExportParityOut(BaseModel):
    """Automated text-layer extraction & DOCX/PDF parity verification summary."""

    format: Literal["pdf", "docx"] | None = None
    filename: str
    pdf_pages: int
    pdf_char_count: int
    docx_char_count: int
    token_parity_ratio: float
    selectable_text_verified: bool
    missing_tokens_sample: list[str]
    passed: bool
