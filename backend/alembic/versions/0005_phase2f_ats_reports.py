"""Phase 2F: ATS compatibility analysis reports table.

Revision ID: 0005_phase2f_ats_reports
Revises: 0004_phase2d_resumes
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType

revision: str = "0005_phase2f_ats_reports"
down_revision: str | Sequence[str] | None = "0004_phase2d_resumes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ats_reports",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "resume_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("resumes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "uploaded_resume_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("uploaded_resumes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("source_label", sa.String(length=180), nullable=False),
        sa.Column("job_title", sa.String(length=160), nullable=False),
        sa.Column("company_name", sa.String(length=160), nullable=False),
        sa.Column("job_description", sa.Text(), nullable=False),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column("analysis_method", sa.String(length=40), nullable=False),
        sa.Column("ai_status", sa.String(length=60), nullable=False),
        sa.Column("category_scores_json", JSONType, nullable=False),
        sa.Column("matched_skills_json", StringListType, nullable=False),
        sa.Column("missing_skills_json", StringListType, nullable=False),
        sa.Column("report_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ats_reports_user_id", "ats_reports", ["user_id"], unique=False)
    op.create_index("ix_ats_reports_resume_id", "ats_reports", ["resume_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_ats_reports_resume_id", table_name="ats_reports")
    op.drop_index("ix_ats_reports_user_id", table_name="ats_reports")
    op.drop_table("ats_reports")
