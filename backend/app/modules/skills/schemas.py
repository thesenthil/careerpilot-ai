"""Pydantic schemas for Skill Taxonomy & Hybrid AI Skill Gap Analyzer."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

LearningMode = Literal[
    "college_student",
    "fresher",
    "campus_placement",
    "internship",
    "career_transition",
    "working_professional",
]

EvidenceStatus = Literal[
    "evidence_supported",
    "self_reported",
    "partially_matched",
    "missing",
    "unknown",
]


class TaxonomyNodeOut(BaseModel):
    slug: str
    canonical_name: str
    category: str
    aliases: list[str]
    prerequisites: list[str]
    related_skills: list[dict[str, str]]
    default_hours: int


class TaxonomyCatalogOut(BaseModel):
    categories: list[str]
    role_presets: list[str]
    learning_modes: list[LearningMode]
    skills: list[TaxonomyNodeOut]


class SkillGapAnalyzeRequest(BaseModel):
    """Analyze skill readiness against target role, 0+ saved/discovered JDs & career goal."""

    target_role: str = Field(default="Backend Software Engineer", min_length=2, max_length=160)
    career_goal_label: str = Field(default="", max_length=200)
    learning_mode: LearningMode = "college_student"
    profile_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    job_posting_ids: list[uuid.UUID] = Field(default_factory=list, max_length=10)
    custom_target_skills: list[str] = Field(default_factory=list, max_length=20)
    available_weekly_hours: int = Field(default=10, ge=1, le=60)
    use_ai: bool = True


class SkillGapItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    skill_name: str
    canonical_slug: str
    category: str
    importance: str
    evidence_status: str
    frequency_across_jds: int
    estimated_hours: int
    priority_rank: int
    prerequisites_json: list[str]
    evidence_sources_json: list[str]
    transferable_from_json: list[str]
    rationale: str


class SkillGapReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    profile_id: uuid.UUID | None
    career_goal_label: str
    target_role: str
    target_job_ids: list[str]
    learning_mode: str
    readiness_score: int
    coverage_pct: float
    scoring_methodology_json: dict[str, Any]
    summary_text: str
    next_actions_json: list[str]
    generation_mode: str
    score_disclaimer: str
    items: list[SkillGapItemOut] = Field(default_factory=list)
    created_at: datetime
