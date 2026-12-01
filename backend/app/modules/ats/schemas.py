"""Pydantic DTOs for the Hybrid ATS Resume Analyzer."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ATSCategoryScores(BaseModel):
    """Decomposed 0-100 compatibility & resume quality sub-scores."""

    required_skills: int = Field(ge=0, le=100)
    preferred_skills: int = Field(ge=0, le=100)
    keyword_relevance: int = Field(ge=0, le=100)
    experience_relevance: int = Field(ge=0, le=100)
    education_requirements: int = Field(ge=0, le=100)
    project_relevance: int = Field(ge=0, le=100)
    structure: int = Field(ge=0, le=100)
    formatting: int = Field(ge=0, le=100)
    bullet_strength: int = Field(ge=0, le=100)
    readability: int = Field(ge=0, le=100)


class ATSEvidenceCitation(BaseModel):
    """Supporting evidence linking a JD requirement to candidate resume text."""

    requirement: str
    requirement_type: Literal["required", "preferred", "general"]
    status: Literal["matched", "partial", "missing"]
    resume_section: str = ""
    evidence_snippet: str = ""
    jd_excerpt: str = ""


class ATSWeakBulletFinding(BaseModel):
    """Weak bullet flagged with constructive guidance (never fabricated metrics)."""

    location: str
    bullet_text: str
    reason: str
    suggestion: str


class ATSPrioritizedAction(BaseModel):
    """Actionable fix ranked by expected compatibility improvement."""

    id: str
    priority: Literal["high", "medium", "low"]
    category: str
    title: str
    description: str
    apply_mode: Literal["summary", "section_order", "none"] = "none"
    proposed_text: str = ""


class ATSReportPayload(BaseModel):
    """Rich structured breakdown stored inside report_json."""

    score_label: str = (
        "Estimated Compatibility Score (0–100) — Indicative analysis, not an official employer ATS."
    )
    ai_notice: str = ""
    recruiter_10s_scan: str = ""
    preferred_matched: list[str] = Field(default_factory=list)
    preferred_missing: list[str] = Field(default_factory=list)
    keyword_matches: list[str] = Field(default_factory=list)
    keyword_missing: list[str] = Field(default_factory=list)
    structure_checks: list[str] = Field(default_factory=list)
    formatting_issues: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)
    readability_summary: str = ""
    weak_bullets: list[ATSWeakBulletFinding] = Field(default_factory=list)
    evidence_citations: list[ATSEvidenceCitation] = Field(default_factory=list)
    prioritized_actions: list[ATSPrioritizedAction] = Field(default_factory=list)


class ATSAnalyzeRequest(BaseModel):
    """Analyze a saved resume or previously uploaded resume against a job description."""

    resume_id: uuid.UUID | None = None
    uploaded_resume_id: uuid.UUID | None = None
    job_title: str = Field(min_length=2, max_length=160)
    company_name: str = Field(default="", max_length=160)
    job_description: str = Field(min_length=20, max_length=15000)
    use_ai: bool = True


class ATSApplyActionsRequest(BaseModel):
    """Apply user-approved safe ATS suggestions onto an authored resume."""

    resume_id: uuid.UUID | None = None
    action_ids: list[str] = Field(min_length=1, max_length=12)
    reanalyze: bool = True


class ATSReportSummaryOut(BaseModel):
    """Compact ATS history entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resume_id: uuid.UUID | None
    uploaded_resume_id: uuid.UUID | None
    source_label: str
    job_title: str
    company_name: str
    overall_score: int
    analysis_method: str
    ai_status: str
    created_at: datetime


class ATSReportOut(ATSReportSummaryOut):
    """Full ATS report including sub-scores, evidence citations, and prioritized actions."""

    job_description: str
    category_scores_json: ATSCategoryScores
    matched_skills_json: list[str]
    missing_skills_json: list[str]
    report_json: ATSReportPayload


class ATSComparisonOut(BaseModel):
    """Before/after ATS report comparison."""

    before_report_id: uuid.UUID
    after_report_id: uuid.UUID
    before_score: int
    after_score: int
    score_delta: int
    category_deltas: dict[str, int]
    newly_matched_skills: list[str]
    still_missing_skills: list[str]
    resolved_issues_count: int


class ATSApplyResponse(BaseModel):
    """Result after applying truth-guarded ATS suggestions and optionally re-analyzing."""

    updated_resume_id: uuid.UUID
    applied_action_ids: list[str]
    new_report: ATSReportOut | None = None
