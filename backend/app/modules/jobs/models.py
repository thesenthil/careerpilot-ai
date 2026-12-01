"""ORM models for job postings, JD decodings, and embeddings."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import JSONType, StringListType, Vector384Type


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class JobPosting(Base):
    """Ingested or discovered job vacancy scoped per user with deduplication & freshness."""

    __tablename__ = "job_postings"
    __table_args__ = (UniqueConstraint("user_id", "dedupe_hash", name="uq_job_user_dedupe"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="manual")
    source_attribution: Mapped[str] = mapped_column(
        String(160), nullable=False, default="Manual / Pasted Entry"
    )
    external_id: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    dedupe_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    company: Mapped[str] = mapped_column(String(180), nullable=False, default="")
    location: Mapped[str] = mapped_column(String(180), nullable=False, default="")
    work_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown")
    employment_type: Mapped[str] = mapped_column(String(40), nullable=False, default="full_time")
    experience_level: Mapped[str] = mapped_column(String(40), nullable=False, default="entry")
    is_india_friendly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_fresher_friendly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    raw_description: Mapped[str] = mapped_column(Text, nullable=False)
    apply_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    source_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    injection_flagged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_saved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    last_viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    latest_match_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latest_match_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    embedding: Mapped[list[float] | None] = mapped_column(Vector384Type, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    decoding: Mapped[JDDecoding | None] = relationship(
        back_populates="job_posting", cascade="all, delete-orphan", uselist=False
    )


class JDDecoding(Base):
    """Structured JD Decoder breakdown linked 1:1 with a JobPosting."""

    __tablename__ = "jd_decodings"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_posting_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("job_postings.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    required_skills: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    preferred_skills: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    experience_years_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    experience_years_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seniority_label: Mapped[str] = mapped_column(String(60), nullable=False, default="entry")
    eligibility_summary: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    education_requirements: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    salary_info: Mapped[str] = mapped_column(
        String(240), nullable=False, default="Not disclosed in posting"
    )
    responsibilities: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    terminology_explained: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    interview_topics: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    red_flags: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    decode_method: Mapped[str] = mapped_column(
        String(40), nullable=False, default="deterministic"
    )
    ai_notice: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    decoded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    job_posting: Mapped[JobPosting] = relationship(back_populates="decoding")
