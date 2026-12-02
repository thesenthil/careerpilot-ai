"""Pydantic schemas for Personalized AI Learning Roadmaps, Tasks, Versions, Resources & Projects."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.skills.schemas import LearningMode

PreferredFormat = Literal["balanced", "hands_on", "video", "reading", "structured"]
BudgetPref = Literal["free_only", "free_preferred", "flexible"]
RoadmapStatus = Literal["active", "paused", "completed"]
TaskStatus = Literal["not_started", "in_progress", "completed", "skipped", "needs_revision"]
DifficultyFeedback = Literal["", "easy", "balanced", "challenging"]

PROGRESS_DISCLAIMER = (
    "Task completion reflects self-paced study progress toward learning goals and does not "
    "automatically constitute verified engineering competence."
)


class RoadmapCreateRequest(BaseModel):
    """Preferences for generating a personalized prerequisite-aware study plan."""

    title: str = Field(default="", max_length=200)
    target_role: str = Field(default="Backend Software Engineer", min_length=2, max_length=160)
    learning_mode: LearningMode = "college_student"
    profile_id: uuid.UUID | None = None
    skill_gap_report_id: uuid.UUID | None = None
    duration_days: int = Field(default=30, ge=5, le=365)
    daily_minutes: int = Field(default=90, ge=15, le=480)
    weekly_days: int = Field(default=5, ge=1, le=7)
    preferred_format: PreferredFormat = "balanced"
    budget_preference: BudgetPref = "free_only"
    target_date: str | None = Field(default=None, max_length=20)
    placement_deadline: str | None = Field(default=None, max_length=20)
    focus_tracks: list[str] = Field(default_factory=list, max_length=10)
    use_ai: bool = True


class RoadmapUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    status: RoadmapStatus | None = None
    daily_minutes: int | None = Field(default=None, ge=15, le=480)
    weekly_days: int | None = Field(default=None, ge=1, le=7)


class RoadmapRegenerateRequest(BaseModel):
    duration_days: int | None = Field(default=None, ge=5, le=365)
    daily_minutes: int | None = Field(default=None, ge=15, le=480)
    weekly_days: int | None = Field(default=None, ge=1, le=7)
    skill_gap_report_id: uuid.UUID | None = None
    change_reason: str = Field(
        default="Regenerated future tasks preserving completed progress", max_length=240
    )
    use_ai: bool = True


class LearningTaskCreateRequest(BaseModel):
    milestone_id: uuid.UUID | None = None
    task_type: str = Field(default="study", max_length=30)
    skill_slug: str = Field(default="general", max_length=80)
    title: str = Field(min_length=2, max_length=240)
    description: str = Field(default="", max_length=1500)
    scheduled_date: str = Field(min_length=8, max_length=20)
    week_number: int = Field(default=1, ge=1, le=60)
    estimated_minutes: int = Field(default=45, ge=10, le=480)


class LearningTaskUpdateRequest(BaseModel):
    status: TaskStatus | None = None
    scheduled_date: str | None = Field(default=None, max_length=20)
    sort_order: int | None = Field(default=None, ge=0, le=500)
    actual_minutes: int | None = Field(default=None, ge=0, le=1000)
    study_notes: str | None = Field(default=None, max_length=3000)
    difficulty_feedback: DifficultyFeedback | None = None
    title: str | None = Field(default=None, min_length=2, max_length=240)


class RoadmapMilestoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    phase_number: int
    week_number: int
    title: str
    objective: str
    prerequisite_skills: list[str]
    skills_covered: list[str]
    estimated_hours: int
    sort_order: int


class LearningTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    milestone_id: uuid.UUID | None
    task_type: str
    skill_slug: str
    title: str
    description: str
    scheduled_date: str
    week_number: int
    estimated_minutes: int
    actual_minutes: int
    status: str
    difficulty_feedback: str
    study_notes: str
    resources_json: list[dict[str, Any]]
    sort_order: int
    completed_at: datetime | None


class RoadmapVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_number: int
    change_reason: str
    snapshot_json: dict[str, Any]
    created_at: datetime


class LearningRoadmapSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    profile_id: uuid.UUID | None
    skill_gap_report_id: uuid.UUID | None
    title: str
    target_role: str
    learning_mode: str
    duration_days: int
    daily_minutes: int
    weekly_days: int
    preferred_format: str
    budget_preference: str
    target_date: str | None
    placement_deadline: str | None
    focus_tracks_json: list[str]
    schedule_fit_summary: str
    status: str
    current_version_number: int
    generation_mode: str
    created_at: datetime
    updated_at: datetime


class LearningRoadmapDetailOut(LearningRoadmapSummaryOut):
    generation_context_json: dict[str, Any]
    adaptation_notes_json: list[dict[str, Any]]
    milestones: list[RoadmapMilestoneOut] = Field(default_factory=list)
    tasks: list[LearningTaskOut] = Field(default_factory=list)
    versions: list[RoadmapVersionOut] = Field(default_factory=list)
    progress_disclaimer: str = PROGRESS_DISCLAIMER


class LearningResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    url: str
    provider_name: str
    category: str
    skill_tags: list[str]
    difficulty: str
    estimated_minutes: int
    resource_type: str
    access_model: str
    is_indian_student_friendly: bool
    source_attribution: str
    last_verified_date: str
    broken_report_count: int
    is_verified: bool
    bookmarked: bool = False
    completed: bool = False
    user_notes: str = ""


class ResourceBookmarkUpdateRequest(BaseModel):
    bookmarked: bool = True
    is_completed: bool = False
    notes: str = Field(default="", max_length=1000)


class ProjectGenerateRequest(BaseModel):
    target_role: str = Field(default="Backend Software Engineer", min_length=2, max_length=160)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    audience_tag: Literal["placement", "final_year", "open_source", "resume_worthy"] = (
        "resume_worthy"
    )
    skill_gap_report_id: uuid.UUID | None = None
    roadmap_id: uuid.UUID | None = None
    available_hours: int = Field(default=16, ge=4, le=120)
    use_ai: bool = True


class ProjectRecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    skill_gap_report_id: uuid.UUID | None
    roadmap_id: uuid.UUID | None
    title: str
    difficulty: str
    audience_tag: str
    problem_statement: str
    learning_objectives: list[str]
    target_skills: list[str]
    prerequisites: list[str]
    tech_stack: list[str]
    core_features: list[str]
    advanced_features: list[str]
    milestones: list[str]
    testing_requirements: str
    deployment_suggestion: str
    estimated_hours: int
    portfolio_checklist: list[str]
    readme_structure: list[str]
    interview_questions: list[str]
    added_to_roadmap: bool
    created_at: datetime


class AddProjectToRoadmapRequest(BaseModel):
    roadmap_id: uuid.UUID


class AdaptationRecommendationOut(BaseModel):
    roadmap_id: uuid.UUID
    needs_adaptation: bool
    reasons: list[str]
    proposed_changes: list[str]
    completed_tasks_preserved: int
    missed_or_overdue_tasks: int
    challenging_tasks: int
    suggested_daily_minutes: int
    approval_required: bool = True


class ApplyAdaptationRequest(BaseModel):
    approved: bool = True
    daily_minutes: int | None = Field(default=None, ge=15, le=480)
    weekly_days: int | None = Field(default=None, ge=1, le=7)
    skill_gap_report_id: uuid.UUID | None = None
    reason: str = Field(default="User-approved adaptive schedule adjustment", max_length=240)


class ProgressEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    roadmap_id: uuid.UUID | None
    task_id: uuid.UUID | None
    event_type: str
    minutes_logged: int
    metadata_json: dict[str, Any]
    created_at: datetime


class ProgressSummaryOut(BaseModel):
    total_roadmaps: int
    active_roadmaps: int
    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    skipped_tasks: int
    needs_revision_tasks: int
    completion_percentage: int
    total_logged_minutes: int
    recent_events: list[ProgressEventOut] = Field(default_factory=list)
    progress_disclaimer: str = PROGRESS_DISCLAIMER
