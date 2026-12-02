"""Normalized SQLAlchemy 2.0 ORM models for Phase 6 AI Interview Prep & Voice Interviewer."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import JSONType, StringListType, Vector384Type


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class InterviewQuestionCategory(Base):
    """Curated question bank taxonomy covering 31 technical, design, and HR topics."""

    __tablename__ = "interview_question_categories"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    group_name: Mapped[str] = mapped_column(String(60), nullable=False, default="technical")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")


class InterviewQuestion(Base):
    """Original verified or user-owned custom interview prompt with structured pedagogy."""

    __tablename__ = "interview_questions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True, nullable=False)
    category_slug: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    question_type: Mapped[str] = mapped_column(String(40), nullable=False, default="technical")
    difficulty: Mapped[str] = mapped_column(
        String(20), index=True, nullable=False, default="medium"
    )
    experience_level: Mapped[str] = mapped_column(
        String(30), index=True, nullable=False, default="entry"
    )
    relevant_roles_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    prompt_md: Mapped[str] = mapped_column(Text, nullable=False)
    expected_concepts_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    common_mistakes_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    follow_up_prompts_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    educational_explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    example_answer: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_assessment_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source_label: Mapped[str] = mapped_column(
        String(40), nullable=False, default="original_curated"
    )
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    versions: Mapped[list[InterviewQuestionVersion]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )
    rubrics: Mapped[list[EvaluationRubric]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )


class InterviewQuestionVersion(Base):
    """Immutable audit snapshot of curated or revised interview questions."""

    __tablename__ = "interview_question_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_questions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    changelog: Mapped[str] = mapped_column(String(240), nullable=False, default="Initial seed")
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    question: Mapped[InterviewQuestion] = relationship(back_populates="versions")


class EvaluationRubric(Base):
    """Structured rubric dimensions and hidden assessment keys separated from public prompts."""

    __tablename__ = "evaluation_rubrics"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_questions.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    category_slug: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    dimensions_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    hidden_answer_key_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_hidden_during_assessment: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    question: Mapped[InterviewQuestion | None] = relationship(back_populates="rubrics")


class InterviewerPersona(Base):
    """Respectful configurable AI interviewer personas without real employer impersonation."""

    __tablename__ = "interviewer_personas"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role_title: Mapped[str] = mapped_column(String(120), nullable=False)
    default_style: Mapped[str] = mapped_column(String(40), nullable=False, default="supportive")
    tone_guidance: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    disclaimer: Mapped[str] = mapped_column(
        String(260),
        nullable=False,
        default=(
            "Simulated educational persona only; does not represent or impersonate any real "
            "interviewer or employer."
        ),
    )


class CompanyPrepPack(Base):
    """Educational company-oriented prep packs with attributed verified public source links."""

    __tablename__ = "company_prep_packs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    company_name: Mapped[str] = mapped_column(String(140), nullable=False)
    company_type: Mapped[str] = mapped_column(String(40), nullable=False, default="product")
    topics_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    format_guidance_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    dsa_topics_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    fundamentals_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    hr_themes_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    behavioral_themes_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    checklist_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    source_urls_json: Mapped[list[dict[str, str]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    verified_date: Mapped[str] = mapped_column(String(20), nullable=False, default="2026-12-02")
    disclaimer: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
        default=(
            "Original educational preparation content based on publicly documented hiring stages; "
            "no official affiliation or confidential company question bank."
        ),
    )


class InterviewSession(Base):
    """User-owned configurable text or voice mock interview session."""

    __tablename__ = "interview_sessions"
    __table_args__ = (Index("ix_interview_sessions_user_created", "user_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    resume_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True
    )
    job_posting_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("job_postings.id", ondelete="SET NULL"), nullable=True
    )
    application_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("applications.id", ondelete="SET NULL"), nullable=True
    )
    company_pack_slug: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    persona_slug: Mapped[str] = mapped_column(
        String(60), nullable=False, default="technical_interviewer"
    )
    interview_type: Mapped[str] = mapped_column(String(50), nullable=False, default="technical")
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="text")
    session_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="guided_practice")
    feedback_timing: Mapped[str] = mapped_column(String(20), nullable=False, default="per_turn")
    communication_style: Mapped[str] = mapped_column(
        String(30), nullable=False, default="supportive"
    )
    target_role: Mapped[str] = mapped_column(
        String(160), nullable=False, default="Software Engineer"
    )
    experience_level: Mapped[str] = mapped_column(String(30), nullable=False, default="entry")
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    current_difficulty_tier: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    status: Mapped[str] = mapped_column(String(30), index=True, nullable=False, default="ready")
    context_snapshot_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    context_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    use_interview_memory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    record_audio_opt_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    external_speech_opt_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    elapsed_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bookmark_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    turns: Mapped[list[InterviewTurn]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewTurn.turn_index.asc()",
    )


class InterviewTurn(Base):
    """Single prompt/response interaction turn within an InterviewSession."""

    __tablename__ = "interview_turns"
    __table_args__ = (Index("ix_interview_turns_session_idx", "session_id", "turn_index"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_index: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    question_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_questions.id", ondelete="SET NULL"),
        nullable=True,
    )
    question_category: Mapped[str] = mapped_column(String(60), nullable=False, default="technical")
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty_tier: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    adaptive_action: Mapped[str] = mapped_column(String(40), nullable=False, default="initial")
    adaptive_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    candidate_answer_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    answer_source: Mapped[str] = mapped_column(String(30), nullable=False, default="text")
    is_skipped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_clarification_request: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_bookmarked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    bookmark_note: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    asked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    response_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    session: Mapped[InterviewSession] = relationship(back_populates="turns")
    evaluation: Mapped[AnswerEvaluation | None] = relationship(
        back_populates="turn", cascade="all, delete-orphan", uselist=False
    )
    speech_metric: Mapped[SpeechMetric | None] = relationship(
        back_populates="turn", cascade="all, delete-orphan", uselist=False
    )


class AnswerEvaluation(Base):
    """Estimated structured evaluation per candidate answer turn."""

    __tablename__ = "interview_evaluations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    turn_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_turns.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    overall_score_est: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    dimension_scores_json: Mapped[dict[str, float]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    strengths_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    missing_concepts_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    incorrect_statements_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    suggested_improvements_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    improved_example_answer: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommended_topics_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    evaluation_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="deterministic_fallback"
    )
    disclaimer: Mapped[str] = mapped_column(
        String(260),
        nullable=False,
        default=(
            "Estimated practice score based strictly on observed answer content; does not "
            "predict employer hiring outcomes."
        ),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    turn: Mapped[InterviewTurn] = relationship(back_populates="evaluation")


class SpeechMetric(Base):
    """Optional objective transcript & pacing metrics (never personality/biometric inference)."""

    __tablename__ = "interview_speech_metrics"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    turn_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_turns.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimated_wpm: Mapped[float | None] = mapped_column(Float, nullable=True)
    filler_word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    filler_words_json: Mapped[dict[str, int]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    repeated_phrases_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    pause_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    transcript_edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    measurement_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default="transcript_derived"
    )
    methodology_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    turn: Mapped[InterviewTurn] = relationship(back_populates="speech_metric")


class AudioArtifact(Base):
    """Opt-in private audio recording metadata with strict consent, caps & deletion control."""

    __tablename__ = "interview_audio_artifacts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    turn_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_turns.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    storage_path: Mapped[str] = mapped_column(String(400), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(80), nullable=False, default="audio/webm")
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    retention_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class InterviewReport(Base):
    """Final completed interview summary, separated sub-scores & personalized coaching plan."""

    __tablename__ = "interview_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    summary_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    technical_score_est: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    behavioral_score_est: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    communication_score_est: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    topic_coverage_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    self_reported_confidence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    strongest_turn_ids_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    weakest_turn_ids_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    missed_concepts_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    star_improvements_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    suggested_coding_slugs_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    suggested_sql_slugs_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    recommended_resources_json: Mapped[list[dict[str, str]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    practice_plan_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    suggested_next_interview: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    report_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="deterministic_fallback"
    )
    disclaimer: Mapped[str] = mapped_column(
        String(280),
        nullable=False,
        default=(
            "Educational preparation summary separated by competency; not a predictive "
            "employability score or guarantee of interview outcome."
        ),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class InterviewMemory(Base):
    """Consent-gated longitudinal learning insights with pgvector semantic recall."""

    __tablename__ = "interview_memories"
    __table_args__ = (Index("ix_interview_memories_user_active", "user_id", "is_active"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    memory_type: Mapped[str] = mapped_column(String(40), nullable=False, default="weak_topic")
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    insight_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_excerpt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.7)
    user_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector384Type, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class InterviewSessionEvent(Base):
    """Auditable non-PII session timeline event backing Interview Replay & recovery."""

    __tablename__ = "interview_session_events"
    __table_args__ = (
        Index("ix_interview_session_events_sess_created", "session_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    turn_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
