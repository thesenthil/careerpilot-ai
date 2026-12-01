"""ORM models for GitHub profile connections, repository snapshots, and portfolio reports."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import JSONType, StringListType


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class GitHubConnection(Base):
    """Connected public GitHub profile / repository target owned by a CareerPilot user."""

    __tablename__ = "github_connections"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    github_username: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    input_target: Mapped[str] = mapped_column(String(320), nullable=False)
    profile_url: Mapped[str] = mapped_column(String(320), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    bio: Mapped[str] = mapped_column(Text, nullable=False, default="")
    avatar_url: Mapped[str] = mapped_column(String(400), nullable=False, default="")
    public_repos_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    followers_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    following_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    profile_metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    last_synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    repositories: Mapped[list[GitHubRepository]] = relationship(
        back_populates="connection",
        cascade="all, delete-orphan",
        order_by="GitHubRepository.stars_count.desc()",
    )
    reports: Mapped[list[PortfolioReport]] = relationship(
        back_populates="connection",
        cascade="all, delete-orphan",
        order_by="PortfolioReport.created_at.desc()",
    )


class GitHubRepository(Base):
    """Inspected public GitHub repository intelligence snapshot with evidence citations."""

    __tablename__ = "github_repositories"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    connection_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("github_connections.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    repo_full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    repo_name: Mapped[str] = mapped_column(String(120), nullable=False)
    html_url: Mapped[str] = mapped_column(String(400), nullable=False)
    homepage_url: Mapped[str] = mapped_column(String(320), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    primary_language: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    languages_json: Mapped[dict[str, int]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    topics: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    license_spdx: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    is_fork: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_private: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    stars_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    forks_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    has_readme: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_tests: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_ci: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_docker: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    readme_excerpt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    inspected_files_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    detected_stack_json: Mapped[dict[str, list[str]]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    architecture_notes_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    security_hygiene_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    documentation_summary_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    evidence_items_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    injection_flagged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    selected_for_report: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    pushed_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    analyzed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    connection: Mapped[GitHubConnection] = relationship(back_populates="repositories")


class PortfolioReport(Base):
    """Explainable AI Portfolio Reviewer readiness report & unapproved import proposals."""

    __tablename__ = "portfolio_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    connection_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("github_connections.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    target_role: Mapped[str] = mapped_column(
        String(160), nullable=False, default="Software Engineer"
    )
    readiness_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    category_scores_json: Mapped[dict[str, int]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    strongest_projects_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    missing_evidence_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    recommendations_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    resume_project_suggestions_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    evidence_breakdown_json: Mapped[dict[str, list[str]]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    ai_review_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    generation_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="deterministic"
    )
    score_disclaimer: Mapped[str] = mapped_column(
        String(280),
        nullable=False,
        default=(
            "Estimated Portfolio Readiness Score reflecting documented code artifacts only — "
            "not an employer rating or hiring probability."
        ),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    connection: Mapped[GitHubConnection] = relationship(back_populates="reports")
