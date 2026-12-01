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
