"""Phase 5A: Normalized Coding Interview Prep, Execution, SQL & Assessment Schema.

Revision ID: 0012_phase5a_coding
Revises: 0011_phase4d_roadmap
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType

revision: str = "0012_phase5a_coding"
down_revision: str | Sequence[str] | None = "0011_phase4d_roadmap"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "coding_topics",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(60), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("category", sa.String(40), nullable=False, server_default="algorithms"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.UniqueConstraint("slug", name="uq_coding_topics_slug"),
    )
    op.create_index("ix_coding_topics_slug", "coding_topics", ["slug"])

    op.create_table(
        "coding_problems",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("primary_topic_slug", sa.String(60), nullable=False),
        sa.Column("topic_tags", StringListType, nullable=False),
        sa.Column("statement_md", sa.Text(), nullable=False),
        sa.Column("input_format_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("output_format_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("constraints_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("examples_json", JSONType, nullable=False),
        sa.Column(
            "expected_time_complexity", sa.String(80), nullable=False, server_default="O(n)"
        ),
        sa.Column(
            "expected_space_complexity", sa.String(80), nullable=False, server_default="O(1)"
        ),
        sa.Column("editorial_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("hints_json", StringListType, nullable=False),
        sa.Column(
            "output_compare_mode",
            sa.String(30),
            nullable=False,
            server_default="normalized_whitespace",
        ),
        sa.Column("float_tolerance", sa.Float(), nullable=False, server_default="1e-6"),
        sa.Column("source_type", sa.String(30), nullable=False, server_default="curated"),
        sa.Column("verification_status", sa.String(30), nullable=False, server_default="verified"),
        sa.Column("is_assessment_eligible", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "owner_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("current_version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("slug", name="uq_coding_problems_slug"),
    )
    op.create_index("ix_coding_problems_slug", "coding_problems", ["slug"])
    op.create_index("ix_coding_problems_diff", "coding_problems", ["difficulty"])
    op.create_index("ix_coding_problems_topic", "coding_problems", ["primary_topic_slug"])
    op.create_index("ix_coding_problems_verif", "coding_problems", ["verification_status"])
    op.create_index("ix_coding_problems_owner", "coding_problems", ["owner_user_id"])

    op.create_table(
        "coding_problem_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("changelog", sa.String(240), nullable=False, server_default="Initial version"),
        sa.Column("snapshot_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coding_problem_versions_pid", "coding_problem_versions", ["problem_id"])

    op.create_table(
        "language_runtimes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("language", sa.String(30), nullable=False),
        sa.Column("display_name", sa.String(80), nullable=False),
        sa.Column("monaco_language", sa.String(30), nullable=False),
        sa.Column("judge0_language_id", sa.Integer(), nullable=False),
        sa.Column("version_label", sa.String(120), nullable=False, server_default=""),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("default_time_limit_s", sa.Float(), nullable=False, server_default="2.0"),
        sa.Column("default_memory_kb", sa.Integer(), nullable=False, server_default="262144"),
        sa.UniqueConstraint("language", name="uq_language_runtimes_lang"),
    )

    op.create_table(
        "problem_starter_code",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("language", sa.String(30), nullable=False),
        sa.Column("starter_code", sa.Text(), nullable=False),
        sa.UniqueConstraint("problem_id", "language", name="uq_starter_problem_lang"),
    )
    op.create_index("ix_problem_starter_code_pid", "problem_starter_code", ["problem_id"])

    op.create_table(
        "problem_test_cases",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_hidden", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_edge_case", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("input_data", sa.Text(), nullable=False),
        sa.Column("expected_output", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
    )
    op.create_index("ix_problem_test_cases_pid", "problem_test_cases", ["problem_id"])
    op.create_index("ix_problem_test_cases_hidden", "problem_test_cases", ["is_hidden"])

    op.create_table(
        "problem_reference_solutions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("language", sa.String(30), nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column("explanation_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("verified_against_tests", sa.Boolean(), nullable=False, server_default="false"),
        sa.UniqueConstraint("problem_id", "language", name="uq_ref_problem_lang"),
    )
    op.create_index("ix_problem_ref_solutions_pid", "problem_reference_solutions", ["problem_id"])

    op.create_table(
        "coding_drafts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("language", sa.String(30), nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False, server_default=""),
        sa.Column("custom_stdin", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "problem_id", "language", name="uq_draft_user_prob_lang"),
    )
    op.create_index("ix_coding_drafts_uid", "coding_drafts", ["user_id"])
    op.create_index("ix_coding_drafts_pid", "coding_drafts", ["problem_id"])

    op.create_table(
        "assessment_definitions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("mode", sa.String(40), nullable=False, server_default="practice"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="45"),
        sa.Column("allow_ai_hints", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("problem_ids_json", StringListType, nullable=False),
        sa.Column("difficulty_mix_json", JSONType, nullable=False),
        sa.Column("disclaimer", sa.String(280), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_assessment_defs_uid", "assessment_definitions", ["user_id"])

    op.create_table(
        "assessment_attempts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "assessment_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("assessment_definitions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(30), nullable=False, server_default="in_progress"),
        sa.Column("selected_language", sa.String(30), nullable=False, server_default="python"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("score_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("results_summary_json", JSONType, nullable=False),
        sa.Column("autosave_state_json", JSONType, nullable=False),
    )
    op.create_index("ix_assessment_attempts_uid", "assessment_attempts", ["user_id"])
    op.create_index("ix_assessment_attempts_aid", "assessment_attempts", ["assessment_id"])

    op.create_table(
        "coding_submissions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("problem_version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "assessment_attempt_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("assessment_attempts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("language", sa.String(30), nullable=False),
        sa.Column("runtime_version", sa.String(120), nullable=False, server_default=""),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column("submission_kind", sa.String(20), nullable=False, server_default="submit_judge"),
        sa.Column("status", sa.String(40), nullable=False, server_default="queued"),
        sa.Column("public_results_json", JSONType, nullable=False),
        sa.Column("hidden_passed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("hidden_total_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("runtime_ms", sa.Float(), nullable=True),
        sa.Column("memory_kb", sa.Integer(), nullable=True),
        sa.Column("stdout_excerpt", sa.Text(), nullable=False, server_default=""),
        sa.Column("stderr_excerpt", sa.Text(), nullable=False, server_default=""),
        sa.Column("compile_error", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coding_submissions_uid", "coding_submissions", ["user_id"])
    op.create_index("ix_coding_submissions_pid", "coding_submissions", ["problem_id"])
    op.create_index("ix_coding_submissions_status", "coding_submissions", ["status"])
    op.create_index("ix_coding_submissions_user_created", "coding_submissions", ["user_id", "created_at"])

    op.create_table(
        "execution_jobs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "submission_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_submissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("worker_provider", sa.String(40), nullable=False, server_default="judge0_ce"),
        sa.Column("external_token", sa.String(120), nullable=False, server_default=""),
        sa.Column("status", sa.String(40), nullable=False, server_default="queued"),
        sa.Column("exit_code", sa.Integer(), nullable=True),
        sa.Column("wall_time_ms", sa.Float(), nullable=True),
        sa.Column("memory_kb", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(60), nullable=False, server_default=""),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_execution_jobs_sid", "execution_jobs", ["submission_id"])
    op.create_index("ix_execution_jobs_uid", "execution_jobs", ["user_id"])

    op.create_table(
        "coding_hint_history",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("hint_level", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("language", sa.String(30), nullable=False, server_default="python"),
        sa.Column("hint_text", sa.Text(), nullable=False),
        sa.Column("generation_mode", sa.String(30), nullable=False, server_default="deterministic"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coding_hint_history_uid", "coding_hint_history", ["user_id"])
    op.create_index("ix_coding_hint_history_pid", "coding_hint_history", ["problem_id"])

    op.create_table(
        "coding_review_reports",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "submission_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_submissions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("review_kind", sa.String(20), nullable=False, server_default="review"),
        sa.Column("summary_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("issues_json", JSONType, nullable=False),
        sa.Column("suggested_patch", sa.Text(), nullable=False, server_default=""),
        sa.Column("concepts_to_revise_json", StringListType, nullable=False),
        sa.Column("generation_mode", sa.String(30), nullable=False, server_default="deterministic"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coding_review_reports_uid", "coding_review_reports", ["user_id"])
    op.create_index("ix_coding_review_reports_pid", "coding_review_reports", ["problem_id"])

    op.create_table(
        "sql_challenges",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("dataset_key", sa.String(60), nullable=False),
        sa.Column("schema_sql", sa.Text(), nullable=False),
        sa.Column("seed_sql", sa.Text(), nullable=False),
        sa.Column("prompt_md", sa.Text(), nullable=False),
        sa.Column("expected_query_sql", sa.Text(), nullable=False),
        sa.Column("expected_columns_json", StringListType, nullable=False),
        sa.Column("expected_rows_json", JSONType, nullable=False),
        sa.Column("order_matters", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("hint_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("explanation_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("slug", name="uq_sql_challenges_slug"),
    )
    op.create_index("ix_sql_challenges_slug", "sql_challenges", ["slug"])
    op.create_index("ix_sql_challenges_diff", "sql_challenges", ["difficulty"])
    op.create_index("ix_sql_challenges_cat", "sql_challenges", ["category"])

    op.create_table(
        "practice_tracks",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(80), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("track_type", sa.String(40), nullable=False, server_default="campus_placement"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("disclaimer", sa.String(260), nullable=False),
        sa.Column("question_count", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("slug", name="uq_practice_tracks_slug"),
    )
    op.create_index("ix_practice_tracks_slug", "practice_tracks", ["slug"])

    op.create_table(
        "practice_questions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "track_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("practice_tracks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("topic", sa.String(40), nullable=False),
        sa.Column("question_type", sa.String(30), nullable=False, server_default="mcq"),
        sa.Column("difficulty", sa.String(20), nullable=False, server_default="easy"),
        sa.Column("prompt_md", sa.Text(), nullable=False),
        sa.Column("code_snippet", sa.Text(), nullable=False, server_default=""),
        sa.Column("options_json", StringListType, nullable=False),
        sa.Column("correct_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("explanation_md", sa.Text(), nullable=False, server_default=""),
    )
    op.create_index("ix_practice_questions_tid", "practice_questions", ["track_id"])
    op.create_index("ix_practice_questions_topic", "practice_questions", ["topic"])

    op.create_table(
        "assessment_submissions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "attempt_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("assessment_attempts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "problem_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "submission_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("coding_submissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("is_accepted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_assessment_submissions_aid", "assessment_submissions", ["attempt_id"])
    op.create_index("ix_assessment_submissions_uid", "assessment_submissions", ["user_id"])

    op.create_table(
        "topic_progress",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("topic_slug", sa.String(60), nullable=False),
        sa.Column("attempted_problems", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("solved_problems", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("accepted_submissions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_submissions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("hints_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("readiness_estimate", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "topic_slug", name="uq_topic_progress_user"),
    )
    op.create_index("ix_topic_progress_uid", "topic_progress", ["user_id"])
    op.create_index("ix_topic_progress_topic", "topic_progress", ["topic_slug"])

    op.create_table(
        "coding_activity_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_type", sa.String(60), nullable=False),
        sa.Column("problem_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("topic_slug", sa.String(60), nullable=False, server_default=""),
        sa.Column("language", sa.String(30), nullable=False, server_default=""),
        sa.Column("metadata_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_coding_activity_uid", "coding_activity_events", ["user_id"])
    op.create_index(
        "ix_coding_activity_user_created",
        "coding_activity_events",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("coding_activity_events")
    op.drop_table("topic_progress")
    op.drop_table("assessment_submissions")
    op.drop_table("practice_questions")
    op.drop_table("practice_tracks")
    op.drop_table("sql_challenges")
    op.drop_table("coding_review_reports")
    op.drop_table("coding_hint_history")
    op.drop_table("execution_jobs")
    op.drop_table("coding_submissions")
    op.drop_table("assessment_attempts")
    op.drop_table("assessment_definitions")
    op.drop_table("coding_drafts")
    op.drop_table("problem_reference_solutions")
    op.drop_table("problem_test_cases")
    op.drop_table("problem_starter_code")
    op.drop_table("language_runtimes")
    op.drop_table("coding_problem_versions")
    op.drop_table("coding_problems")
    op.drop_table("coding_topics")
