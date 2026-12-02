"""Phase 6A: Normalized AI Interview Prep, Voice Session, Memory & Replay Schema.

Revision ID: 0013_phase6a_interviews
Revises: 0012_phase5a_coding
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType, Vector384Type

revision: str = "0013_phase6a_interviews"
down_revision: str | Sequence[str] | None = "0012_phase5a_coding"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "interview_question_categories",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("group_name", sa.String(length=60), nullable=False, server_default="technical"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.UniqueConstraint("slug", name="uq_interview_categories_slug"),
    )
    op.create_index(
        "ix_interview_question_categories_slug", "interview_question_categories", ["slug"]
    )

    op.create_table(
        "interview_questions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=140), nullable=False),
        sa.Column("category_slug", sa.String(length=60), nullable=False),
        sa.Column("topic", sa.String(length=120), nullable=False),
        sa.Column("question_type", sa.String(length=40), nullable=False, server_default="technical"),
        sa.Column("difficulty", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("experience_level", sa.String(length=30), nullable=False, server_default="entry"),
        sa.Column("relevant_roles_json", StringListType, nullable=False),
        sa.Column("prompt_md", sa.Text(), nullable=False),
        sa.Column("expected_concepts_json", StringListType, nullable=False),
        sa.Column("common_mistakes_json", StringListType, nullable=False),
        sa.Column("follow_up_prompts_json", StringListType, nullable=False),
        sa.Column("educational_explanation", sa.Text(), nullable=False, server_default=""),
        sa.Column("example_answer", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "is_assessment_only", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "source_label", sa.String(length=40), nullable=False, server_default="original_curated"
        ),
        sa.Column(
            "owner_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("slug", name="uq_interview_questions_slug"),
    )
    op.create_index("ix_interview_questions_slug", "interview_questions", ["slug"])
    op.create_index("ix_interview_questions_category", "interview_questions", ["category_slug"])
    op.create_index("ix_interview_questions_diff", "interview_questions", ["difficulty"])
    op.create_index("ix_interview_questions_lvl", "interview_questions", ["experience_level"])
    op.create_index("ix_interview_questions_owner", "interview_questions", ["owner_user_id"])

    op.create_table(
        "interview_question_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "question_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_questions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("changelog", sa.String(length=240), nullable=False),
        sa.Column("snapshot_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_interview_question_versions_qid", "interview_question_versions", ["question_id"]
    )

    op.create_table(
        "evaluation_rubrics",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "question_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_questions.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("category_slug", sa.String(length=60), nullable=False),
        sa.Column("dimensions_json", StringListType, nullable=False),
        sa.Column("hidden_answer_key_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "is_hidden_during_assessment",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.create_index("ix_evaluation_rubrics_qid", "evaluation_rubrics", ["question_id"])
    op.create_index("ix_evaluation_rubrics_cat", "evaluation_rubrics", ["category_slug"])

    op.create_table(
        "interviewer_personas",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("role_title", sa.String(length=120), nullable=False),
        sa.Column(
            "default_style", sa.String(length=40), nullable=False, server_default="supportive"
        ),
        sa.Column("tone_guidance", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("disclaimer", sa.String(length=260), nullable=False),
        sa.UniqueConstraint("slug", name="uq_interviewer_personas_slug"),
    )
    op.create_index("ix_interviewer_personas_slug", "interviewer_personas", ["slug"])

    op.create_table(
        "company_prep_packs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("company_name", sa.String(length=140), nullable=False),
        sa.Column("company_type", sa.String(length=40), nullable=False, server_default="product"),
        sa.Column("topics_json", StringListType, nullable=False),
        sa.Column("format_guidance_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("dsa_topics_json", StringListType, nullable=False),
        sa.Column("fundamentals_json", StringListType, nullable=False),
        sa.Column("hr_themes_json", StringListType, nullable=False),
        sa.Column("behavioral_themes_json", StringListType, nullable=False),
        sa.Column("checklist_json", StringListType, nullable=False),
        sa.Column("source_urls_json", JSONType, nullable=False),
        sa.Column("verified_date", sa.String(length=20), nullable=False),
        sa.Column("disclaimer", sa.String(length=300), nullable=False),
        sa.UniqueConstraint("slug", name="uq_company_prep_packs_slug"),
    )
    op.create_index("ix_company_prep_packs_slug", "company_prep_packs", ["slug"])

    op.create_table(
        "interview_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "profile_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "resume_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("resumes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "job_posting_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("job_postings.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "application_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("applications.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("company_pack_slug", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("persona_slug", sa.String(length=60), nullable=False),
        sa.Column("interview_type", sa.String(length=50), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("session_mode", sa.String(length=30), nullable=False),
        sa.Column("feedback_timing", sa.String(length=20), nullable=False),
        sa.Column("communication_style", sa.String(length=30), nullable=False),
        sa.Column("target_role", sa.String(length=160), nullable=False),
        sa.Column("experience_level", sa.String(length=30), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False),
        sa.Column("current_difficulty_tier", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("language", sa.String(length=16), nullable=False, server_default="en"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("question_count", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="ready"),
        sa.Column("context_snapshot_json", JSONType, nullable=False),
        sa.Column(
            "context_approved", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column(
            "use_interview_memory", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "record_audio_opt_in", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "external_speech_opt_in",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("elapsed_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("bookmark_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("metadata_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interview_sessions_user_id", "interview_sessions", ["user_id"])
    op.create_index("ix_interview_sessions_status", "interview_sessions", ["status"])
    op.create_index(
        "ix_interview_sessions_user_created", "interview_sessions", ["user_id", "created_at"]
    )

    op.create_table(
        "interview_turns",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("turn_index", sa.Integer(), nullable=False),
        sa.Column(
            "question_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_questions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("question_category", sa.String(length=60), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("difficulty_tier", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("adaptive_action", sa.String(length=40), nullable=False),
        sa.Column("adaptive_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("candidate_answer_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("answer_source", sa.String(length=30), nullable=False, server_default="text"),
        sa.Column("is_skipped", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "is_clarification_request",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("is_bookmarked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("bookmark_note", sa.String(length=240), nullable=False, server_default=""),
        sa.Column("asked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("response_latency_ms", sa.Integer(), nullable=True),
    )
    op.create_index("ix_interview_turns_session_id", "interview_turns", ["session_id"])
    op.create_index("ix_interview_turns_user_id", "interview_turns", ["user_id"])
    op.create_index(
        "ix_interview_turns_session_idx", "interview_turns", ["session_id", "turn_index"]
    )

    op.create_table(
        "interview_evaluations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "turn_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_turns.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("overall_score_est", sa.Float(), nullable=False, server_default="0"),
        sa.Column("dimension_scores_json", JSONType, nullable=False),
        sa.Column("strengths_json", StringListType, nullable=False),
        sa.Column("missing_concepts_json", StringListType, nullable=False),
        sa.Column("incorrect_statements_json", StringListType, nullable=False),
        sa.Column("suggested_improvements_json", StringListType, nullable=False),
        sa.Column("improved_example_answer", sa.Text(), nullable=False, server_default=""),
        sa.Column("recommended_topics_json", StringListType, nullable=False),
        sa.Column("evaluation_mode", sa.String(length=30), nullable=False),
        sa.Column("disclaimer", sa.String(length=260), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("turn_id", name="uq_interview_eval_turn"),
    )
    op.create_index("ix_interview_evaluations_sess", "interview_evaluations", ["session_id"])
    op.create_index("ix_interview_evaluations_user", "interview_evaluations", ["user_id"])

    op.create_table(
        "interview_speech_metrics",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "turn_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_turns.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("estimated_wpm", sa.Float(), nullable=True),
        sa.Column("filler_word_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("filler_words_json", JSONType, nullable=False),
        sa.Column("repeated_phrases_json", StringListType, nullable=False),
        sa.Column("pause_duration_ms", sa.Integer(), nullable=True),
        sa.Column("response_latency_ms", sa.Integer(), nullable=True),
        sa.Column(
            "transcript_edited", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column("measurement_source", sa.String(length=40), nullable=False),
        sa.Column("methodology_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("turn_id", name="uq_interview_speech_turn"),
    )
    op.create_index("ix_interview_speech_sess", "interview_speech_metrics", ["session_id"])
    op.create_index("ix_interview_speech_user", "interview_speech_metrics", ["user_id"])

    op.create_table(
        "interview_audio_artifacts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "turn_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_turns.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("storage_path", sa.String(length=400), nullable=False),
        sa.Column("mime_type", sa.String(length=80), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interview_audio_sess", "interview_audio_artifacts", ["session_id"])
    op.create_index("ix_interview_audio_user", "interview_audio_artifacts", ["user_id"])

    op.create_table(
        "interview_reports",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("summary_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("technical_score_est", sa.Float(), nullable=False, server_default="0"),
        sa.Column("behavioral_score_est", sa.Float(), nullable=False, server_default="0"),
        sa.Column("communication_score_est", sa.Float(), nullable=False, server_default="0"),
        sa.Column("topic_coverage_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("self_reported_confidence", sa.Integer(), nullable=True),
        sa.Column("strongest_turn_ids_json", StringListType, nullable=False),
        sa.Column("weakest_turn_ids_json", StringListType, nullable=False),
        sa.Column("missed_concepts_json", StringListType, nullable=False),
        sa.Column("star_improvements_json", StringListType, nullable=False),
        sa.Column("suggested_coding_slugs_json", StringListType, nullable=False),
        sa.Column("suggested_sql_slugs_json", StringListType, nullable=False),
        sa.Column("recommended_resources_json", JSONType, nullable=False),
        sa.Column("practice_plan_json", JSONType, nullable=False),
        sa.Column("suggested_next_interview", sa.String(length=240), nullable=False),
        sa.Column("report_mode", sa.String(length=30), nullable=False),
        sa.Column("disclaimer", sa.String(length=280), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("session_id", name="uq_interview_report_session"),
    )
    op.create_index("ix_interview_reports_user", "interview_reports", ["user_id"])

    op.create_table(
        "interview_memories",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("memory_type", sa.String(length=40), nullable=False),
        sa.Column("topic", sa.String(length=120), nullable=False),
        sa.Column("insight_text", sa.Text(), nullable=False),
        sa.Column("evidence_excerpt", sa.Text(), nullable=False, server_default=""),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.7"),
        sa.Column("user_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("embedding", Vector384Type, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interview_memories_user", "interview_memories", ["user_id"])
    op.create_index(
        "ix_interview_memories_user_active", "interview_memories", ["user_id", "is_active"]
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_interview_memories_embedding_hnsw "
            "ON interview_memories USING hnsw (embedding vector_cosine_ops)"
        )

    op.create_table(
        "interview_session_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("turn_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("payload_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interview_events_sess", "interview_session_events", ["session_id"])
    op.create_index("ix_interview_events_user", "interview_session_events", ["user_id"])
    op.create_index(
        "ix_interview_session_events_sess_created",
        "interview_session_events",
        ["session_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("interview_session_events")
    op.drop_table("interview_memories")
    op.drop_table("interview_reports")
    op.drop_table("interview_audio_artifacts")
    op.drop_table("interview_speech_metrics")
    op.drop_table("interview_evaluations")
    op.drop_table("interview_turns")
    op.drop_table("interview_sessions")
    op.drop_table("company_prep_packs")
    op.drop_table("interviewer_personas")
    op.drop_table("evaluation_rubrics")
    op.drop_table("interview_question_versions")
    op.drop_table("interview_questions")
    op.drop_table("interview_question_categories")
