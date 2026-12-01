"""Phase 4A: GitHub connections, repository snapshots, and portfolio reports tables.

Revision ID: 0009_phase4a_github
Revises: 0008_phase3e_copilot
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType

revision: str = "0009_phase4a_github"
down_revision: str | Sequence[str] | None = "0008_phase3e_copilot"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "github_connections",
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
        sa.Column("github_username", sa.String(length=80), nullable=False),
        sa.Column("input_target", sa.String(length=320), nullable=False),
        sa.Column("profile_url", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("bio", sa.Text(), nullable=False),
        sa.Column("avatar_url", sa.String(length=400), nullable=False),
        sa.Column("public_repos_count", sa.Integer(), nullable=False),
        sa.Column("followers_count", sa.Integer(), nullable=False),
        sa.Column("following_count", sa.Integer(), nullable=False),
        sa.Column("profile_metadata_json", JSONType, nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_github_connections_user_id", "github_connections", ["user_id"])
    op.create_index(
        "ix_github_connections_github_username", "github_connections", ["github_username"]
    )

    op.create_table(
        "github_repositories",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "connection_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("github_connections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("repo_full_name", sa.String(length=200), nullable=False),
        sa.Column("repo_name", sa.String(length=120), nullable=False),
        sa.Column("html_url", sa.String(length=400), nullable=False),
        sa.Column("homepage_url", sa.String(length=320), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("primary_language", sa.String(length=60), nullable=False),
        sa.Column("languages_json", JSONType, nullable=False),
        sa.Column("topics", StringListType, nullable=False),
        sa.Column("license_spdx", sa.String(length=60), nullable=False),
        sa.Column("is_fork", sa.Boolean(), nullable=False),
        sa.Column("is_private", sa.Boolean(), nullable=False),
        sa.Column("stars_count", sa.Integer(), nullable=False),
        sa.Column("forks_count", sa.Integer(), nullable=False),
        sa.Column("has_readme", sa.Boolean(), nullable=False),
        sa.Column("has_tests", sa.Boolean(), nullable=False),
        sa.Column("has_ci", sa.Boolean(), nullable=False),
        sa.Column("has_docker", sa.Boolean(), nullable=False),
        sa.Column("readme_excerpt", sa.Text(), nullable=False),
        sa.Column("inspected_files_json", JSONType, nullable=False),
        sa.Column("detected_stack_json", JSONType, nullable=False),
        sa.Column("architecture_notes_json", StringListType, nullable=False),
        sa.Column("security_hygiene_json", StringListType, nullable=False),
        sa.Column("documentation_summary_json", JSONType, nullable=False),
        sa.Column("evidence_items_json", JSONType, nullable=False),
        sa.Column("injection_flagged", sa.Boolean(), nullable=False),
        sa.Column("selected_for_report", sa.Boolean(), nullable=False),
        sa.Column("pushed_at", sa.String(length=40), nullable=True),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_github_repositories_connection_id", "github_repositories", ["connection_id"])
    op.create_index("ix_github_repositories_user_id", "github_repositories", ["user_id"])

    op.create_table(
        "portfolio_reports",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "connection_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("github_connections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "profile_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("target_role", sa.String(length=160), nullable=False),
        sa.Column("readiness_score", sa.Integer(), nullable=False),
        sa.Column("category_scores_json", JSONType, nullable=False),
        sa.Column("strongest_projects_json", JSONType, nullable=False),
        sa.Column("missing_evidence_json", StringListType, nullable=False),
        sa.Column("recommendations_json", JSONType, nullable=False),
        sa.Column("resume_project_suggestions_json", JSONType, nullable=False),
        sa.Column("evidence_breakdown_json", JSONType, nullable=False),
        sa.Column("ai_review_summary", sa.Text(), nullable=False),
        sa.Column("generation_mode", sa.String(length=30), nullable=False),
        sa.Column("score_disclaimer", sa.String(length=280), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_portfolio_reports_user_id", "portfolio_reports", ["user_id"])
    op.create_index("ix_portfolio_reports_connection_id", "portfolio_reports", ["connection_id"])


def downgrade() -> None:
    op.drop_index("ix_portfolio_reports_connection_id", table_name="portfolio_reports")
    op.drop_index("ix_portfolio_reports_user_id", table_name="portfolio_reports")
    op.drop_table("portfolio_reports")

    op.drop_index("ix_github_repositories_user_id", table_name="github_repositories")
    op.drop_index("ix_github_repositories_connection_id", table_name="github_repositories")
    op.drop_table("github_repositories")

    op.drop_index("ix_github_connections_github_username", table_name="github_connections")
    op.drop_index("ix_github_connections_user_id", table_name="github_connections")
    op.drop_table("github_connections")
