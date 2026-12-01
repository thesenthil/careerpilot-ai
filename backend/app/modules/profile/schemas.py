"""Pydantic DTOs for candidate profiles and evidence entries."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ContactInfo(BaseModel):
    """Structured personal and contact links for a profile."""

    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""
    website_url: str = ""


class CareerPreferences(BaseModel):
    """Candidate job search and role preferences feeding future Career Twin."""

    desired_locations: list[str] = Field(default_factory=list)
    work_modes: list[Literal["onsite", "hybrid", "remote"]] = Field(default_factory=list)
    employment_types: list[Literal["full_time", "internship", "contract", "part_time"]] = Field(
        default_factory=list
    )
    target_salary_currency: str = "USD"
    target_salary_min: int | None = Field(default=None, ge=0)
    availability: str = ""
    relocation_open: bool = False


SkillType = Literal["technical", "soft"]
ExperienceEntryType = Literal["full_time", "internship", "part_time", "contract", "volunteering"]


class SkillCreate(BaseModel):
    """Create or attach a technical or soft skill to a profile."""

    name: str = Field(min_length=1, max_length=80)
    skill_type: SkillType = "technical"
    category: str = Field(default="Technical", max_length=60)
    proficiency: int = Field(default=3, ge=1, le=5)


class SkillOut(BaseModel):
    """Serialized profile skill."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    skill_type: str
    category: str
    proficiency: int
    evidence_source: str
    verified: bool


class ExperienceCreate(BaseModel):
    """Create a work, internship, or volunteering experience."""

    role: str = Field(min_length=1, max_length=160)
    company: str = Field(min_length=1, max_length=160)
    location: str = Field(default="", max_length=120)
    entry_type: ExperienceEntryType = "full_time"
    is_internship: bool = False
    is_volunteering: bool = False
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False
    bullets_md: str = ""
    sort_order: int = 0


class ExperienceOut(BaseModel):
    """Serialized experience entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: str
    company: str
    location: str
    entry_type: str
    is_internship: bool
    is_volunteering: bool
    start_date: date | None
    end_date: date | None
    is_current: bool
    bullets_md: str
    sort_order: int


class ProjectCreate(BaseModel):
    """Create a project entry."""

    name: str = Field(min_length=1, max_length=160)
    url: str = Field(default="", max_length=500)
    repo_full_name: str | None = Field(default=None, max_length=200)
    bullets_md: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    sort_order: int = 0


class ProjectOut(BaseModel):
    """Serialized project entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    url: str
    repo_full_name: str | None
    bullets_md: str
    tech_stack: list[str]
    sort_order: int


class EducationCreate(BaseModel):
    """Create an education entry."""

    institution: str = Field(min_length=1, max_length=200)
    degree: str = Field(min_length=1, max_length=160)
    field_of_study: str = Field(default="", max_length=160)
    start_year: int | None = Field(default=None, ge=1950, le=2040)
    end_year: int | None = Field(default=None, ge=1950, le=2045)
    gpa: str = Field(default="", max_length=20)
    highlights_md: str = ""


class EducationOut(BaseModel):
    """Serialized education entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution: str
    degree: str
    field_of_study: str
    start_year: int | None
    end_year: int | None
    gpa: str
    highlights_md: str


class CertificationCreate(BaseModel):
    """Create a certification or license entry."""

    name: str = Field(min_length=1, max_length=200)
    issuer: str = Field(min_length=1, max_length=160)
    issued_at: date | None = None
    credential_id: str = Field(default="", max_length=120)
    verify_url: str = Field(default="", max_length=500)


class CertificationOut(BaseModel):
    """Serialized certification entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    issuer: str
    issued_at: date | None
    credential_id: str
    verify_url: str


class AchievementCreate(BaseModel):
    """Create an achievement or award entry."""

    title: str = Field(min_length=1, max_length=200)
    issuer_or_context: str = Field(default="", max_length=160)
    date_label: str = Field(default="", max_length=60)
    description_md: str = ""
    url: str = Field(default="", max_length=500)
    sort_order: int = 0


class AchievementOut(BaseModel):
    """Serialized achievement entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    issuer_or_context: str
    date_label: str
    description_md: str
    url: str
    sort_order: int


LanguageProficiency = Literal["Native", "Fluent", "Professional", "Conversational", "Basic"]


class LanguageCreate(BaseModel):
    """Attach a spoken/written language to a profile."""

    name: str = Field(min_length=1, max_length=80)
    proficiency: LanguageProficiency = "Professional"


class LanguageOut(BaseModel):
    """Serialized language proficiency entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    proficiency: str


ExperienceLevel = Literal["student", "intern", "fresher", "entry", "mid", "senior", "lead"]


class ProfileCreate(BaseModel):
    """Create a role-targeted profile."""

    name: str = Field(min_length=1, max_length=120)
    is_default: bool = False
    headline: str = ""
    summary: str = ""
    contact_json: ContactInfo = Field(default_factory=ContactInfo)
    career_preferences_json: CareerPreferences = Field(default_factory=CareerPreferences)
    target_roles: list[str] = Field(default_factory=list)
    experience_level: ExperienceLevel = "entry"


class ProfileUpdate(BaseModel):
    """Partial profile update."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    is_default: bool | None = None
    headline: str | None = None
    summary: str | None = None
    contact_json: ContactInfo | None = None
    career_preferences_json: CareerPreferences | None = None
    target_roles: list[str] | None = None
    experience_level: ExperienceLevel | None = None


class ProfileSummaryOut(BaseModel):
    """Lightweight profile card summary."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    is_default: bool
    headline: str
    target_roles: list[str]
    experience_level: str
    updated_at: datetime


class ProfileDetailOut(BaseModel):
    """Full profile including all nested evidence sections."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    is_default: bool
    headline: str
    summary: str
    contact_json: ContactInfo
    career_preferences_json: CareerPreferences
    target_roles: list[str]
    experience_level: str
    skills: list[SkillOut]
    experiences: list[ExperienceOut]
    projects: list[ProjectOut]
    educations: list[EducationOut]
    certifications: list[CertificationOut]
    achievements: list[AchievementOut]
    languages: list[LanguageOut]
    created_at: datetime
    updated_at: datetime
