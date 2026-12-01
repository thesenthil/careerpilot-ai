"""Phase 4C: Normalized Skill Taxonomy and Hybrid Skill Gap Analyzer tables.

Revision ID: 0010_phase4c_skills
Revises: 0009_phase4a_github
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType, Vector384Type

revision: str = "0010_phase4c_skills"
down_revision: str | Sequence[str] | None = "0009_phase4a_github"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "skill_taxonomy_nodes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("canonical_name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("aliases", StringListType, nullable=False),
        sa.Column("prerequisites", StringListType, nullable=False),
        sa.Column("related_slugs", StringListType, nullable=False),
        sa.Column("embedding", Vector384Type, nullable=True),
    )
    op.create_index("ix_skill_taxonomy_nodes_slug", "skill_taxonomy_nodes", ["slug"], unique=True)
    op.create_index("ix_skill_taxonomy_nodes_category", "skill_taxonomy_nodes", ["category"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_skill_taxonomy_nodes_embedding_hnsw "
            "ON skill_taxonomy_nodes USING hnsw (embedding vector_cosine_ops)"
        )

    op.create_table(
        "skill_gap_reports",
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
        sa.Column("career_goal_label", sa.String(length=200), nullable=False),
        sa.Column("target_role", sa.String(length=160), nullable=False),
        sa.Column("target_job_ids", StringListType, nullable=False),
        sa.Column("learning_mode", sa.String(length=40), nullable=False),
        sa.Column("readiness_score", sa.Integer(), nullable=False),
        sa.Column("coverage_pct", sa.Float(), nullable=False),
        sa.Column("scoring_methodology_json", JSONType, nullable=False),
        sa.Column("summary_text", sa.Text(), nullable=False),
        sa.Column("next_actions_json", StringListType, nullable=False),
        sa.Column("generation_mode", sa.String(length=30), nullable=False),
        sa.Column("score_disclaimer", sa.String(length=300), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_skill_gap_reports_user_id", "skill_gap_reports", ["user_id"])

    op.create_table(
        "skill_gap_items",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "report_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("skill_gap_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("skill_name", sa.String(length=120), nullable=False),
        sa.Column("canonical_slug", sa.String(length=80), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("importance", sa.String(length=20), nullable=False),
        sa.Column("evidence_status", sa.String(length=30), nullable=False),
        sa.Column("frequency_across_jds", sa.Integer(), nullable=False),
        sa.Column("estimated_hours", sa.Integer(), nullable=False),
        sa.Column("priority_rank", sa.Integer(), nullable=False),
        sa.Column("prerequisites_json", StringListType, nullable=False),
        sa.Column("evidence_sources_json", StringListType, nullable=False),
        sa.Column("transferable_from_json", StringListType, nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
    )
    op.create_index("ix_skill_gap_items_report_id", "skill_gap_items", ["report_id"])
    op.create_index("ix_skill_gap_items_user_id", "skill_gap_items", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_skill_gap_items_user_id", table_name="skill_gap_items")
    op.drop_index("ix_skill_gap_items_report_id", table_name="skill_gap_items")
    op.drop_table("skill_gap_items")

    op.drop_index("ix_skill_gap_reports_user_id", table_name="skill_gap_reports")
    op.drop_table("skill_gap_reports")

    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_skill_taxonomy_nodes_embedding_hnsw")
    op.drop_index("ix_skill_taxonomy_nodes_category", table_name="skill_taxonomy_nodes")
    op.drop_index("ix_skill_taxonomy_nodes_slug", table_name="skill_taxonomy_nodes")
    op.drop_table("skill_taxonomy_nodes")
