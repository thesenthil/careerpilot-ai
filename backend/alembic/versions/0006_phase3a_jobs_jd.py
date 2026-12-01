"""Phase 3A: Job Postings and JD Decodings tables with pgvector embedding support.

Revision ID: 0006_phase3a_jobs_jd
Revises: 0005_phase2f_ats_reports
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType, Vector384Type

revision: str = "0006_phase3a_jobs_jd"
down_revision: str | Sequence[str] | None = "0005_phase2f_ats_reports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "job_postings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source", sa.String(length=40), nullable=False),
        sa.Column("source_attribution", sa.String(length=160), nullable=False),
        sa.Column("external_id", sa.String(length=240), nullable=False),
        sa.Column("dedupe_hash", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("company", sa.String(length=180), nullable=False),
        sa.Column("location", sa.String(length=180), nullable=False),
        sa.Column("work_mode", sa.String(length=30), nullable=False),
        sa.Column("employment_type", sa.String(length=40), nullable=False),
        sa.Column("experience_level", sa.String(length=40), nullable=False),
        sa.Column("is_india_friendly", sa.Boolean(), nullable=False),
        sa.Column("is_fresher_friendly", sa.Boolean(), nullable=False),
        sa.Column("raw_description", sa.Text(), nullable=False),
        sa.Column("apply_url", sa.String(length=500), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=False),
        sa.Column("injection_flagged", sa.Boolean(), nullable=False),
        sa.Column("is_saved", sa.Boolean(), nullable=False),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_viewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latest_match_score", sa.Integer(), nullable=True),
        sa.Column("latest_match_json", JSONType, nullable=False),
        sa.Column("embedding", Vector384Type, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "dedupe_hash", name="uq_job_user_dedupe"),
    )
    op.create_index("ix_job_postings_user_id", "job_postings", ["user_id"], unique=False)

    op.create_table(
        "jd_decodings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "job_posting_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("job_postings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("required_skills", StringListType, nullable=False),
        sa.Column("preferred_skills", StringListType, nullable=False),
        sa.Column("experience_years_min", sa.Integer(), nullable=True),
        sa.Column("experience_years_max", sa.Integer(), nullable=True),
        sa.Column("seniority_label", sa.String(length=60), nullable=False),
        sa.Column("eligibility_summary", sa.String(length=500), nullable=False),
        sa.Column("education_requirements", StringListType, nullable=False),
        sa.Column("salary_info", sa.String(length=240), nullable=False),
        sa.Column("responsibilities", StringListType, nullable=False),
        sa.Column("terminology_explained", JSONType, nullable=False),
        sa.Column("interview_topics", StringListType, nullable=False),
        sa.Column("red_flags", StringListType, nullable=False),
        sa.Column("decode_method", sa.String(length=40), nullable=False),
        sa.Column("ai_notice", sa.String(length=300), nullable=False),
        sa.Column("decoded_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("job_posting_id"),
    )
    op.create_index("ix_jd_decodings_user_id", "jd_decodings", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_jd_decodings_user_id", table_name="jd_decodings")
    op.drop_table("jd_decodings")
    op.drop_index("ix_job_postings_user_id", table_name="job_postings")
    op.drop_table("job_postings")
