"""ORM models for Learning Roadmaps, Versions, Tasks, Free Resources & Project Ideas."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import JSONType, StringListType

TASK_STATUSES: tuple[str, ...] = (
    "not_started",
    "in_progress",
    "completed",
    "skipped",
    "needs_revision",
)


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class LearningRoadmap(Base):
    """Adaptive user-owned study plan with prerequisite-ordered milestones & version history."""

    __tablename__ = "learning_roadmaps"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    skill_gap_report_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("skill_gap_reports.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    target_role: Mapped[str] = mapped_column(String(160), nullable=False)
    learning_mode: Mapped[str] = mapped_column(
        String(40), nullable=False, default="college_student"
    )
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    daily_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    weekly_days: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    preferred_format: Mapped[str] = mapped_column(String(30), nullable=False, default="balanced")
    budget_preference: Mapped[str] = mapped_column(String(30), nullable=False, default="free_only")
    target_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    placement_deadline: Mapped[str | None] = mapped_column(String(20), nullable=True)
    focus_tracks_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    schedule_fit_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    current_version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    generation_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="deterministic"
    )
    generation_context_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    adaptation_notes_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    milestones: Mapped[list[RoadmapMilestone]] = relationship(
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapMilestone.sort_order.asc()",
    )
    tasks: Mapped[list[LearningTask]] = relationship(
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="LearningTask.sort_order.asc()",
    )
    versions: Mapped[list[RoadmapVersion]] = relationship(
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapVersion.version_number.desc()",
    )


class RoadmapVersion(Base):
    """Historical snapshot created on initial generation, regeneration, or adaptation."""

    __tablename__ = "roadmap_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("learning_roadmaps.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    change_reason: Mapped[str] = mapped_column(String(280), nullable=False, default="")
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    roadmap: Mapped[LearningRoadmap] = relationship(back_populates="versions")


class RoadmapMilestone(Base):
    """Phase/weekly milestone inside a learning roadmap."""

    __tablename__ = "roadmap_milestones"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("learning_roadmaps.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    phase_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False, default="")
    prerequisite_skills: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    skills_covered: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    estimated_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    roadmap: Mapped[LearningRoadmap] = relationship(back_populates="milestones")


class LearningTask(Base):
    """Scheduled actionable task (study, practice, project, revision, interview prep)."""

    __tablename__ = "learning_tasks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("learning_roadmaps.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    milestone_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roadmap_milestones.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    task_type: Mapped[str] = mapped_column(String(30), nullable=False, default="study")
    skill_slug: Mapped[str] = mapped_column(String(80), nullable=False, default="general")
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    scheduled_date: Mapped[str] = mapped_column(String(20), nullable=False)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    actual_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="not_started")
    difficulty_feedback: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    study_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    resources_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    roadmap: Mapped[LearningRoadmap] = relationship(back_populates="tasks")


class LearningResource(Base):
    """Curated, URL-validated learning resource entry with transparent cost & attribution."""

    __tablename__ = "learning_resources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    skill_tags: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="beginner")
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    resource_type: Mapped[str] = mapped_column(String(40), nullable=False, default="documentation")
    access_model: Mapped[str] = mapped_column(String(40), nullable=False, default="fully_free")
    is_indian_student_friendly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_attribution: Mapped[str] = mapped_column(String(200), nullable=False)
    last_verified_date: Mapped[str] = mapped_column(String(20), nullable=False)
    broken_report_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ResourceBookmark(Base):
    """User bookmark & completion status for curated learning resources."""

    __tablename__ = "resource_bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "resource_id", name="uq_user_resource_bookmark"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("learning_resources.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class ProjectRecommendation(Base):
    """Original portfolio-building project brief tailored to user's skill gaps & schedule."""

    __tablename__ = "project_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_gap_report_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("skill_gap_reports.id", ondelete="SET NULL"), nullable=True
    )
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("learning_roadmaps.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, default="intermediate")
    audience_tag: Mapped[str] = mapped_column(String(40), nullable=False, default="resume_worthy")
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    learning_objectives: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    target_skills: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    prerequisites: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    tech_stack: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    core_features: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    advanced_features: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    milestones: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    testing_requirements: Mapped[str] = mapped_column(Text, nullable=False, default="")
    deployment_suggestion: Mapped[str] = mapped_column(Text, nullable=False, default="")
    estimated_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=16)
    portfolio_checklist: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    readme_structure: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    interview_questions: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    added_to_roadmap: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class LearningProgressEvent(Base):
    """Structured progress telemetry preparing reusable analytics for Phase 5-7."""

    __tablename__ = "learning_progress_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("learning_roadmaps.id", ondelete="SET NULL"), nullable=True
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("learning_tasks.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    minutes_logged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
