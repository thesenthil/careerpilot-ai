"""Phase 4D: Roadmaps, Versions, Milestones, Tasks, Resources, Projects, Progress Events.

Revision ID: 0011_phase4d_roadmap
Revises: 0010_phase4c_skills
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType

revision: str = "0011_phase4d_roadmap"
down_revision: str | Sequence[str] | None = "0010_phase4c_skills"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learning_roadmaps",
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
            "skill_gap_report_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("skill_gap_reports.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("target_role", sa.String(length=160), nullable=False),
        sa.Column("learning_mode", sa.String(length=40), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=False),
        sa.Column("daily_minutes", sa.Integer(), nullable=False),
        sa.Column("weekly_days", sa.Integer(), nullable=False),
        sa.Column("preferred_format", sa.String(length=30), nullable=False),
        sa.Column("budget_preference", sa.String(length=30), nullable=False),
        sa.Column("target_date", sa.String(length=20), nullable=True),
        sa.Column("placement_deadline", sa.String(length=20), nullable=True),
        sa.Column("focus_tracks_json", StringListType, nullable=False),
        sa.Column("schedule_fit_summary", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("current_version_number", sa.Integer(), nullable=False),
        sa.Column("generation_mode", sa.String(length=30), nullable=False),
        sa.Column("generation_context_json", JSONType, nullable=False),
        sa.Column("adaptation_notes_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learning_roadmaps_user_id", "learning_roadmaps", ["user_id"])

    op.create_table(
        "roadmap_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "roadmap_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("learning_roadmaps.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("change_reason", sa.String(length=280), nullable=False),
        sa.Column("snapshot_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_roadmap_versions_roadmap_id", "roadmap_versions", ["roadmap_id"])

    op.create_table(
        "roadmap_milestones",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "roadmap_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("learning_roadmaps.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("phase_number", sa.Integer(), nullable=False),
        sa.Column("week_number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("prerequisite_skills", StringListType, nullable=False),
        sa.Column("skills_covered", StringListType, nullable=False),
        sa.Column("estimated_hours", sa.Integer(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
    )
    op.create_index("ix_roadmap_milestones_roadmap_id", "roadmap_milestones", ["roadmap_id"])

    op.create_table(
        "learning_tasks",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "roadmap_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("learning_roadmaps.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "milestone_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("roadmap_milestones.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("task_type", sa.String(length=30), nullable=False),
        sa.Column("skill_slug", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("scheduled_date", sa.String(length=20), nullable=False),
        sa.Column("week_number", sa.Integer(), nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("actual_minutes", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("difficulty_feedback", sa.String(length=20), nullable=False),
        sa.Column("study_notes", sa.Text(), nullable=False),
        sa.Column("resources_json", JSONType, nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learning_tasks_roadmap_id", "learning_tasks", ["roadmap_id"])
    op.create_index("ix_learning_tasks_user_id", "learning_tasks", ["user_id"])

    op.create_table(
        "learning_resources",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("provider_name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("skill_tags", StringListType, nullable=False),
        sa.Column("difficulty", sa.String(length=30), nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("resource_type", sa.String(length=40), nullable=False),
        sa.Column("access_model", sa.String(length=40), nullable=False),
        sa.Column("is_indian_student_friendly", sa.Boolean(), nullable=False),
        sa.Column("source_attribution", sa.String(length=200), nullable=False),
        sa.Column("last_verified_date", sa.String(length=20), nullable=False),
        sa.Column("broken_report_count", sa.Integer(), nullable=False),
        sa.Column("is_verified", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_learning_resources_slug", "learning_resources", ["slug"], unique=True)
    op.create_index("ix_learning_resources_category", "learning_resources", ["category"])

    op.create_table(
        "resource_bookmarks",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "resource_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("learning_resources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "resource_id", name="uq_user_resource_bookmark"),
    )
    op.create_index("ix_resource_bookmarks_user_id", "resource_bookmarks", ["user_id"])
    op.create_index("ix_resource_bookmarks_resource_id", "resource_bookmarks", ["resource_id"])

    op.create_table(
        "project_recommendations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "skill_gap_report_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("skill_gap_reports.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "roadmap_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("learning_roadmaps.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("difficulty", sa.String(length=30), nullable=False),
        sa.Column("audience_tag", sa.String(length=40), nullable=False),
        sa.Column("problem_statement", sa.Text(), nullable=False),
        sa.Column("learning_objectives", StringListType, nullable=False),
        sa.Column("target_skills", StringListType, nullable=False),
        sa.Column("prerequisites", StringListType, nullable=False),
        sa.Column("tech_stack", StringListType, nullable=False),
        sa.Column("core_features", StringListType, nullable=False),
        sa.Column("advanced_features", StringListType, nullable=False),
        sa.Column("milestones", StringListType, nullable=False),
        sa.Column("testing_requirements", sa.Text(), nullable=False),
        sa.Column("deployment_suggestion", sa.Text(), nullable=False),
        sa.Column("estimated_hours", sa.Integer(), nullable=False),
        sa.Column("portfolio_checklist", StringListType, nullable=False),
        sa.Column("readme_structure", StringListType, nullable=False),
        sa.Column("interview_questions", StringListType, nullable=False),
        sa.Column("added_to_roadmap", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_project_recommendations_user_id", "project_recommendations", ["user_id"])

    op.create_table(
        "learning_progress_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "roadmap_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("learning_roadmaps.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "task_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("learning_tasks.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("minutes_logged", sa.Integer(), nullable=False),
        sa.Column("metadata_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learning_progress_events_user_id", "learning_progress_events", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_learning_progress_events_user_id", table_name="learning_progress_events")
    op.drop_table("learning_progress_events")
    op.drop_index("ix_project_recommendations_user_id", table_name="project_recommendations")
    op.drop_table("project_recommendations")
    op.drop_index("ix_resource_bookmarks_resource_id", table_name="resource_bookmarks")
    op.drop_index("ix_resource_bookmarks_user_id", table_name="resource_bookmarks")
    op.drop_table("resource_bookmarks")
    op.drop_index("ix_learning_resources_category", table_name="learning_resources")
    op.drop_index("ix_learning_resources_slug", table_name="learning_resources")
    op.drop_table("learning_resources")
    op.drop_index("ix_learning_tasks_user_id", table_name="learning_tasks")
    op.drop_index("ix_learning_tasks_roadmap_id", table_name="learning_tasks")
    op.drop_table("learning_tasks")
    op.drop_index("ix_roadmap_milestones_roadmap_id", table_name="roadmap_milestones")
    op.drop_table("roadmap_milestones")
    op.drop_index("ix_roadmap_versions_roadmap_id", table_name="roadmap_versions")
    op.drop_table("roadmap_versions")
    op.drop_index("ix_learning_roadmaps_user_id", table_name="learning_roadmaps")
    op.drop_table("learning_roadmaps")
