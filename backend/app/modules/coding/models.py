"""Normalized SQLAlchemy ORM models for Phase 5 Coding Interview Preparation."""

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
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.types import JSONType, StringListType


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class CodingTopic(Base):
    """Canonical coding topic catalog aligned with core DSA and SQL competencies."""

    __tablename__ = "coding_topics"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="algorithms")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")


class CodingProblem(Base):
    """Original coding problem definition with explicit verification & assessment gating."""

    __tablename__ = "coding_problems"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    primary_topic_slug: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    topic_tags: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    statement_md: Mapped[str] = mapped_column(Text, nullable=False)
    input_format_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    output_format_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    constraints_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    examples_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    expected_time_complexity: Mapped[str] = mapped_column(
        String(80), nullable=False, default="O(n)"
    )
    expected_space_complexity: Mapped[str] = mapped_column(
        String(80), nullable=False, default="O(1)"
    )
    editorial_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hints_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    output_compare_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="normalized_whitespace"
    )
    float_tolerance: Mapped[float] = mapped_column(Float, nullable=False, default=1e-6)
    source_type: Mapped[str] = mapped_column(String(30), nullable=False, default="curated")
    verification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="verified", index=True
    )
    is_assessment_eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    current_version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    versions: Mapped[list[CodingProblemVersion]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )
    starters: Mapped[list[ProblemStarterCode]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )
    test_cases: Mapped[list[ProblemTestCase]] = relationship(
        back_populates="problem",
        cascade="all, delete-orphan",
        order_by="ProblemTestCase.sort_order.asc()",
    )
    reference_solutions: Mapped[list[ProblemReferenceSolution]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )


class CodingProblemVersion(Base):
    """Immutable version snapshot for each curated or verified generated coding problem."""

    __tablename__ = "coding_problem_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    changelog: Mapped[str] = mapped_column(String(240), nullable=False, default="Initial version")
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    problem: Mapped[CodingProblem] = relationship(back_populates="versions")


class LanguageRuntime(Base):
    """Configured execution runtime registry reflecting verified availability state."""

    __tablename__ = "language_runtimes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    language: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    monaco_language: Mapped[str] = mapped_column(String(30), nullable=False)
    judge0_language_id: Mapped[int] = mapped_column(Integer, nullable=False)
    version_label: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    default_time_limit_s: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    default_memory_kb: Mapped[int] = mapped_column(Integer, nullable=False, default=262_144)


class ProblemStarterCode(Base):
    """Per-language starter scaffold for a coding problem."""

    __tablename__ = "problem_starter_code"
    __table_args__ = (UniqueConstraint("problem_id", "language", name="uq_starter_problem_lang"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(String(30), nullable=False)
    starter_code: Mapped[str] = mapped_column(Text, nullable=False)

    problem: Mapped[CodingProblem] = relationship(back_populates="starters")


class ProblemTestCase(Base):
    """Public or hidden test cases; hidden cases are excluded from user detail endpoints."""

    __tablename__ = "problem_test_cases"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    is_edge_case: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    input_data: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")

    problem: Mapped[CodingProblem] = relationship(back_populates="test_cases")


class ProblemReferenceSolution(Base):
    """Verified reference implementation kept strictly behind learning-mode reveal rules."""

    __tablename__ = "problem_reference_solutions"
    __table_args__ = (UniqueConstraint("problem_id", "language", name="uq_ref_problem_lang"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(String(30), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    verified_against_tests: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    problem: Mapped[CodingProblem] = relationship(back_populates="reference_solutions")


class CodingDraft(Base):
    """User-owned autosaved editor draft per problem and programming language."""

    __tablename__ = "coding_drafts"
    __table_args__ = (
        UniqueConstraint("user_id", "problem_id", "language", name="uq_draft_user_prob_lang"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(String(30), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False, default="")
    custom_stdin: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class AssessmentDefinition(Base):
    """Configurable or system-seeded timed coding assessment blueprint."""

    __tablename__ = "assessment_definitions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    mode: Mapped[str] = mapped_column(String(40), nullable=False, default="practice")
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=45)
    allow_ai_hints: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    problem_ids_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    difficulty_mix_json: Mapped[dict[str, int]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    disclaimer: Mapped[str] = mapped_column(
        String(280),
        nullable=False,
        default=(
            "Practice assessment scores measure internal problem completion only and are not "
            "official employer examinations."
        ),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class AssessmentAttempt(Base):
    """User-owned timed assessment session with server-authoritative deadline & autosave."""

    __tablename__ = "assessment_attempts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assessment_definitions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="in_progress")
    selected_language: Mapped[str] = mapped_column(String(30), nullable=False, default="python")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    results_summary_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )
    autosave_state_json: Mapped[dict[str, Any]] = mapped_column(
        JSONType, nullable=False, default=dict
    )


class CodingSubmission(Base):
    """User-owned code run or judged submission record (distinguishes run vs judged)."""

    __tablename__ = "coding_submissions"
    __table_args__ = (
        Index("ix_coding_submissions_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    problem_version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    assessment_attempt_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assessment_attempts.id", ondelete="SET NULL"),
        nullable=True,
    )
    language: Mapped[str] = mapped_column(String(30), nullable=False)
    runtime_version: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    submission_kind: Mapped[str] = mapped_column(String(20), nullable=False, default="submit_judge")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="queued", index=True)
    public_results_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    hidden_passed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hidden_total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    runtime_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    memory_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stdout_excerpt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    stderr_excerpt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    compile_error: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class ExecutionJob(Base):
    """Per-test-case or custom execution telemetry trace behind CodeExecutionGateway."""

    __tablename__ = "execution_jobs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_submissions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    worker_provider: Mapped[str] = mapped_column(String(40), nullable=False, default="judge0_ce")
    external_token: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="queued")
    exit_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wall_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    memory_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_code: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CodingHintHistory(Base):
    """Progressive Socratic AI mentor hints scoped per user and coding problem."""

    __tablename__ = "coding_hint_history"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    hint_level: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    language: Mapped[str] = mapped_column(String(30), nullable=False, default="python")
    hint_text: Mapped[str] = mapped_column(Text, nullable=False)
    generation_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="deterministic"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class CodingReviewReport(Base):
    """AI debugger or readability/complexity review report tied to user code and verdict."""

    __tablename__ = "coding_review_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    submission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("coding_submissions.id", ondelete="SET NULL"),
        nullable=True,
    )
    review_kind: Mapped[str] = mapped_column(String(20), nullable=False, default="review")
    summary_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    issues_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    suggested_patch: Mapped[str] = mapped_column(Text, nullable=False, default="")
    concepts_to_revise_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    generation_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="deterministic"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class SQLChallenge(Base):
    """Isolated read-only SQL interview practice problem with synthetic schema & dataset."""

    __tablename__ = "sql_challenges"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    dataset_key: Mapped[str] = mapped_column(String(60), nullable=False)
    schema_sql: Mapped[str] = mapped_column(Text, nullable=False)
    seed_sql: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_md: Mapped[str] = mapped_column(Text, nullable=False)
    expected_query_sql: Mapped[str] = mapped_column(Text, nullable=False)
    expected_columns_json: Mapped[list[str]] = mapped_column(
        StringListType, nullable=False, default=list
    )
    expected_rows_json: Mapped[list[list[Any]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    order_matters: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    hint_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    explanation_md: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class PracticeTrack(Base):
    """Campus placement and foundational CS track container (no employer affiliation claimed)."""

    __tablename__ = "practice_tracks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    track_type: Mapped[str] = mapped_column(String(40), nullable=False, default="campus_placement")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    disclaimer: Mapped[str] = mapped_column(
        String(260),
        nullable=False,
        default=(
            "Original educational practice content inspired by general engineering hiring topics — "
            "not official or confidential employer test questions."
        ),
    )
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    questions: Mapped[list[PracticeQuestion]] = relationship(
        back_populates="track", cascade="all, delete-orphan"
    )


class PracticeQuestion(Base):
    """Original verified MCQ, pseudocode, or output prediction placement question."""

    __tablename__ = "practice_questions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    track_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("practice_tracks.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    topic: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    question_type: Mapped[str] = mapped_column(String(30), nullable=False, default="mcq")
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="easy")
    prompt_md: Mapped[str] = mapped_column(Text, nullable=False)
    code_snippet: Mapped[str] = mapped_column(Text, nullable=False, default="")
    options_json: Mapped[list[str]] = mapped_column(StringListType, nullable=False, default=list)
    correct_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    explanation_md: Mapped[str] = mapped_column(Text, nullable=False, default="")

    track: Mapped[PracticeTrack] = relationship(back_populates="questions")


class AssessmentSubmission(Base):
    """Links submissions created inside a timed mock coding assessment attempt."""

    __tablename__ = "assessment_submissions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assessment_attempts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False
    )
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("coding_submissions.id", ondelete="CASCADE"), nullable=False
    )
    is_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class TopicProgress(Base):
    """Evidence-based per-user coding topic readiness tracking."""

    __tablename__ = "topic_progress"
    __table_args__ = (UniqueConstraint("user_id", "topic_slug", name="uq_topic_progress_user"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic_slug: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    attempted_problems: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    solved_problems: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    accepted_submissions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_submissions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hints_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    readiness_estimate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class CodingActivityEvent(Base):
    """Auditable non-PII coding practice, execution, SQL, and quiz events per user."""

    __tablename__ = "coding_activity_events"
    __table_args__ = (Index("ix_coding_activity_user_created", "user_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    problem_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    topic_slug: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    language: Mapped[str] = mapped_column(String(30), nullable=False, default="")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
