"""ORM models for normalized skill taxonomy, skill gap reports, and prioritized gap items."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import JSONType, StringListType, Vector384Type


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class SkillTaxonomyNode(Base):
    """Normalized skill node persisted cleanly with optional 384-dim semantic embedding."""

    __tablename__ = "skill_taxonomy_nodes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    aliases: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    prerequisites: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    related_slugs: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    embedding: Mapped[list[float] | None] = mapped_column(Vector384Type, nullable=True)


class SkillGapReport(Base):
    """User-owned hybrid AI skill gap evaluation report across profile, resume, GitHub & JDs."""

    __tablename__ = "skill_gap_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    career_goal_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    target_role: Mapped[str] = mapped_column(String(160), nullable=False)
    target_job_ids: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    learning_mode: Mapped[str] = mapped_column(
        String(40), nullable=False, default="college_student"
    )
    readiness_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    coverage_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    scoring_methodology_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    summary_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    next_actions_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    generation_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="deterministic"
    )
    score_disclaimer: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
        default=(
            "Estimated Career Readiness Score measures documented evidence alignment across "
            "Profile, Resume, and GitHub artifacts — never claims verified proficiency."
        ),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    items: Mapped[list[SkillGapItem]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="SkillGapItem.priority_rank.asc()",
    )


class SkillGapItem(Base):
    """Normalized skill gap item classifying evidence status and learning priority."""

    __tablename__ = "skill_gap_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("skill_gap_reports.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False)
    canonical_slug: Mapped[str] = mapped_column(String(80), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    importance: Mapped[str] = mapped_column(String(20), nullable=False, default="required")
    evidence_status: Mapped[str] = mapped_column(String(30), nullable=False, default="missing")
    frequency_across_jds: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    estimated_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    priority_rank: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    prerequisites_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    evidence_sources_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    transferable_from_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")

    report: Mapped[SkillGapReport] = relationship(back_populates="items")
