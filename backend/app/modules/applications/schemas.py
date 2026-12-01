"""Pydantic schemas for AI Application Copilot and Smart Application Tracker."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ApplicationStatus = Literal[
    "saved",
    "tailoring",
    "applied",
    "assessment",
    "interview",
    "offer",
    "rejected",
    "archived",
]

CopilotDocType = Literal[
    "cover_letter",
    "application_email",
    "recruiter_message",
    "linkedin_outreach",
    "referral_request",
    "follow_up_email",
]

CopilotTone = Literal["professional", "warm", "concise"]


class CopilotGenerateRequest(BaseModel):
    """Input payload for generating a truth-grounded application document."""

    doc_type: CopilotDocType
    tone: CopilotTone = "professional"
    job_posting_id: uuid.UUID | None = None
    application_id: uuid.UUID | None = None
    profile_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    target_role: str = Field(default="", max_length=200)
    company_name: str = Field(default="", max_length=160)
    recipient_name: str = Field(default="", max_length=120)
    custom_instructions: str = Field(default="", max_length=1000)
    use_ai: bool = True


class CopilotUpdateRequest(BaseModel):
    """Manual editing payload supporting in-place update or version branching."""

    title: str | None = Field(default=None, min_length=1, max_length=240)
    subject_line: str | None = Field(default=None, max_length=240)
    body_text: str | None = Field(default=None, min_length=5, max_length=12000)
    tone: CopilotTone | None = None
    save_as_new_version: bool = True


class CopilotDocumentOut(BaseModel):
    """Serialized Copilot draft with truth-guard evidence and version lineage."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_posting_id: uuid.UUID | None
    application_id: uuid.UUID | None
    profile_id: uuid.UUID | None
    resume_id: uuid.UUID | None
    parent_document_id: uuid.UUID | None
    root_document_id: uuid.UUID | None
    version_number: int
    doc_type: str
    tone: str
    title: str
    subject_line: str
    body_text: str
    generation_mode: str
    ai_model_used: str
    used_evidence_facts: list[str]
    missing_jd_requirements: list[str]
    truth_warnings_json: list[str]
    review_notice: str = (
        "Draft only — CareerPilot AI never submits applications or sends emails automatically."
    )
    created_at: datetime
    updated_at: datetime


class StatusHistoryEntry(BaseModel):
    status: ApplicationStatus
    changed_at: str
    note: str = ""


class ApplicationCreateRequest(BaseModel):
    """Create a tracked job application pipeline entry."""

    job_posting_id: uuid.UUID | None = None
    profile_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    resume_version_id: uuid.UUID | None = None
    company_name: str = Field(default="", max_length=180)
    role_title: str = Field(default="", max_length=240)
    location: str = Field(default="", max_length=180)
    job_url: str = Field(default="", max_length=500)
    status: ApplicationStatus = "saved"
    applied_at: datetime | None = None
    interview_at: datetime | None = None
    follow_up_at: datetime | None = None
    notes: str = Field(default="", max_length=5000)


class ApplicationUpdateRequest(BaseModel):
    """Update tracked application metadata, dates, resume link, or notes."""

    company_name: str | None = Field(default=None, min_length=1, max_length=180)
    role_title: str | None = Field(default=None, min_length=1, max_length=240)
    location: str | None = Field(default=None, max_length=180)
    job_url: str | None = Field(default=None, max_length=500)
    resume_id: uuid.UUID | None = None
    resume_version_id: uuid.UUID | None = None
    applied_at: datetime | None = None
    interview_at: datetime | None = None
    follow_up_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=5000)


class ApplicationStatusChangeRequest(BaseModel):
    """Move an application across pipeline stages with an audit note."""

    status: ApplicationStatus
    note: str = Field(default="", max_length=300)
    applied_at: datetime | None = None
    interview_at: datetime | None = None
    follow_up_at: datetime | None = None


class ApplicationOut(BaseModel):
    """Serialized tracked application with audit trail & linked draft count."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_posting_id: uuid.UUID | None
    profile_id: uuid.UUID | None
    resume_id: uuid.UUID | None
    resume_version_id: uuid.UUID | None
    company_name: str
    role_title: str
    location: str
    job_url: str
    status: str
    applied_at: datetime | None
    interview_at: datetime | None
    follow_up_at: datetime | None
    notes: str
    status_history_json: list[StatusHistoryEntry]
    document_count: int = 0
    created_at: datetime
    updated_at: datetime


class ApplicationStatusBucket(BaseModel):
    status: ApplicationStatus
    count: int


class ApplicationAnalyticsOut(BaseModel):
    """Pipeline summary & conversion funnel counts for Smart Application Tracker."""

    total_applications: int
    active_applications: int
    by_status: list[ApplicationStatusBucket]
    upcoming_interviews: int
    pending_follow_ups: int
    interview_rate_pct: float
    offer_rate_pct: float
