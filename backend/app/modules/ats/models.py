"""ORM model for ATS analysis reports with strict user ownership."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.types import JSONType, StringListType


class ATSReport(Base):
    """Persisted ATS compatibility report (deterministic + optional grounded AI review)."""

    __tablename__ = "ats_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resume_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    uploaded_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("uploaded_resumes.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_label: Mapped[str] = mapped_column(String(180), nullable=False)
    job_title: Mapped[str] = mapped_column(String(160), nullable=False)
    company_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    analysis_method: Mapped[str] = mapped_column(
        String(40), default="deterministic", nullable=False
    )
    ai_status: Mapped[str] = mapped_column(String(60), default="completed", nullable=False)
    category_scores_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, default=dict, nullable=False
    )
    matched_skills_json: Mapped[list[str]] = mapped_column(
        StringListType, default=list, nullable=False
    )
    missing_skills_json: Mapped[list[str]] = mapped_column(
        StringListType, default=list, nullable=False
    )
    report_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
