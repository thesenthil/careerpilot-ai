"""Phase 3E: Smart Application Tracker and AI Application Copilot tables.

Revision ID: 0008_phase3e_copilot
Revises: 0007_phase3c_profile_pgvector
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType, StringListType

revision: str = "0008_phase3e_copilot"
down_revision: str | Sequence[str] | None = "0007_phase3c_profile_pgvector"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "applications",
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
            sa.ForeignKey("job_postings.id", ondelete="SET NULL"),
            nullable=True,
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
            "resume_version_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("resume_versions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("company_name", sa.String(length=180), nullable=False),
        sa.Column("role_title", sa.String(length=240), nullable=False),
        sa.Column("location", sa.String(length=180), nullable=False),
        sa.Column("job_url", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("interview_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("follow_up_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("status_history_json", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_applications_user_id", "applications", ["user_id"], unique=False)
    op.create_index(
        "ix_applications_job_posting_id", "applications", ["job_posting_id"], unique=False
    )
    op.create_index("ix_applications_status", "applications", ["status"], unique=False)

    op.create_table(
        "copilot_documents",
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
            sa.ForeignKey("job_postings.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "application_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("applications.id", ondelete="SET NULL"),
            nullable=True,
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
            "parent_document_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("copilot_documents.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("root_document_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("doc_type", sa.String(length=40), nullable=False),
        sa.Column("tone", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("subject_line", sa.String(length=240), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("generation_mode", sa.String(length=30), nullable=False),
        sa.Column("ai_model_used", sa.String(length=80), nullable=False),
        sa.Column("used_evidence_facts", StringListType, nullable=False),
        sa.Column("missing_jd_requirements", StringListType, nullable=False),
        sa.Column("truth_warnings_json", StringListType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_copilot_documents_user_id", "copilot_documents", ["user_id"], unique=False)
    op.create_index(
        "ix_copilot_documents_job_posting_id",
        "copilot_documents",
        ["job_posting_id"],
        unique=False,
    )
    op.create_index(
        "ix_copilot_documents_application_id",
        "copilot_documents",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        "ix_copilot_documents_root_document_id",
        "copilot_documents",
        ["root_document_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_copilot_documents_root_document_id", table_name="copilot_documents")
    op.drop_index("ix_copilot_documents_application_id", table_name="copilot_documents")
    op.drop_index("ix_copilot_documents_job_posting_id", table_name="copilot_documents")
    op.drop_index("ix_copilot_documents_user_id", table_name="copilot_documents")
    op.drop_table("copilot_documents")

    op.drop_index("ix_applications_status", table_name="applications")
    op.drop_index("ix_applications_job_posting_id", table_name="applications")
    op.drop_index("ix_applications_user_id", table_name="applications")
    op.drop_table("applications")
