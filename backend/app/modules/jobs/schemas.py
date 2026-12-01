"""Pydantic schemas for Job Postings, JD Decoder, URL Import, Discovery & Matching."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TerminologyExplanation(BaseModel):
    term: str
    plain_english: str
    evidence_quote: str = ""


class JDDecodingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_posting_id: uuid.UUID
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
    decode_method: str
    ai_notice: str
    decoded_at: datetime


class JobPostingCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    company: str = Field(default="", max_length=180)
    location: str = Field(default="", max_length=180)
    work_mode: Literal["remote", "hybrid", "onsite", "unknown"] = "unknown"
    employment_type: Literal["internship", "full_time", "contract", "part_time", "unknown"] = (
        "full_time"
    )
    raw_description: str = Field(min_length=20, max_length=25_000)
    apply_url: str = Field(default="", max_length=500)
    auto_decode: bool = True


class JobURLImportRequest(BaseModel):
    url: str = Field(min_length=10, max_length=500)
    title_override: str = Field(default="", max_length=240)
    company_override: str = Field(default="", max_length=180)
    auto_decode: bool = True


class JobDecodeRequest(BaseModel):
    use_ai: bool = True


class JobPostingSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source: str
    source_attribution: str
    title: str
    company: str
    location: str
    work_mode: str
    employment_type: str
    experience_level: str
    is_india_friendly: bool
    is_fresher_friendly: bool
    apply_url: str
    source_url: str
    is_saved: bool
    posted_at: datetime | None
    fetched_at: datetime
    last_viewed_at: datetime | None
    latest_match_score: int | None
    latest_match_json: dict[str, Any]
    created_at: datetime


class JobPostingDetailOut(JobPostingSummaryOut):
    raw_description: str
    injection_flagged: bool
    decoding: JDDecodingOut | None = None


class ProviderStatusOut(BaseModel):
    provider: str
    status: str
    count: int
    detail: str = ""


class DiscoveredJobOut(BaseModel):
    source: str
    source_attribution: str
    external_id: str
    dedupe_hash: str
    title: str
    company: str
    location: str
    work_mode: str
    employment_type: str
    experience_level: str
    is_india_friendly: bool
    is_fresher_friendly: bool
    description: str
    apply_url: str
    source_url: str
    posted_at: datetime | None
    freshness_label: str
    tags: list[str]


JobSourceType = Literal["remotive", "arbeitnow", "greenhouse", "lever"]


def _default_job_sources() -> list[JobSourceType]:
    return ["remotive", "arbeitnow", "greenhouse", "lever"]


class JobDiscoverRequest(BaseModel):
    query: str = Field(default="", max_length=120)
    sources: list[JobSourceType] = Field(default_factory=_default_job_sources)
    greenhouse_boards: list[str] = Field(default_factory=list, max_length=6)
    lever_boards: list[str] = Field(default_factory=list, max_length=6)
    india_only: bool = False
    fresher_only: bool = False
    remote_only: bool = False
    save_top_n: int = Field(default=0, ge=0, le=10)


class JobDiscoverResponse(BaseModel):
    results: list[DiscoveredJobOut]
    total_count: int
    persisted_count: int
    provider_statuses: list[ProviderStatusOut]


class IngestDiscoveredJobRequest(BaseModel):
    source: str = Field(min_length=2, max_length=40)
    source_attribution: str = Field(min_length=2, max_length=160)
    external_id: str = Field(default="", max_length=240)
    title: str = Field(min_length=2, max_length=240)
    company: str = Field(default="", max_length=180)
    location: str = Field(default="", max_length=180)
    work_mode: str = Field(default="unknown", max_length=30)
    employment_type: str = Field(default="full_time", max_length=40)
    raw_description: str = Field(min_length=20, max_length=25_000)
    apply_url: str = Field(default="", max_length=500)
    source_url: str = Field(default="", max_length=500)
    posted_at: datetime | None = None
    auto_decode: bool = True


class JobEvidenceItem(BaseModel):
    requirement: str
    requirement_type: Literal["required", "preferred"]
    matched: bool
    evidence_source: str = ""
    evidence_snippet: str = ""


class JobConstraintCheck(BaseModel):
    label: str
    status: Literal["matched", "partial", "mismatch"]
    detail: str


class JobMatchRequest(BaseModel):
    profile_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None


class JobMatchOut(BaseModel):
    job_posting_id: uuid.UUID
    profile_id: uuid.UUID | None
    compatibility_score: int = Field(ge=0, le=100)
    score_disclaimer: str = (
        "Estimated Compatibility Score (0–100) — Indicative fit analysis, not a hiring probability."
    )
    skill_overlap_score: int = Field(ge=0, le=100)
    semantic_similarity_score: int = Field(ge=0, le=100)
    experience_alignment_score: int = Field(ge=0, le=100)
    preference_fit_score: int = Field(ge=0, le=100)
    matched_requirements: list[str]
    missing_requirements: list[str]
    evidence: list[JobEvidenceItem]
    constraint_checks: list[JobConstraintCheck]
    improvement_suggestions: list[str]
    embedding_model: str
    pgvector_used: bool


class JobRecommendationItemOut(BaseModel):
    job: JobPostingSummaryOut
    match: JobMatchOut


class JobCompareRequest(BaseModel):
    job_ids: list[uuid.UUID] = Field(min_length=2, max_length=4)
    profile_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None


class JobCompareItemOut(BaseModel):
    id: uuid.UUID
    title: str
    company: str
    location: str
    work_mode: str
    employment_type: str
    is_india_friendly: bool
    is_fresher_friendly: bool
    salary_info: str
    compatibility_score: int
    matched_requirements: list[str]
    missing_requirements: list[str]
    eligibility_summary: str
