"""Pydantic schemas for uploaded resumes and parsed editable drafts."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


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
