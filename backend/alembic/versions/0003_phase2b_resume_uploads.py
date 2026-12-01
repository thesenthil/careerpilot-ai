"""Phase 2B: Uploaded resumes table for PDF/DOCX parsing and history.

Revision ID: 0003_phase2b_resume_uploads
Revises: 0002_phase2a_profile_ext
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType

revision: str = "0003_phase2b_resume_uploads"
down_revision: str | Sequence[str] | None = "0002_phase2a_profile_ext"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "uploaded_resumes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_extension", sa.String(length=10), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("storage_rel_path", sa.String(length=500), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("parsed_draft_json", JSONType, nullable=False),
        sa.Column("warnings_json", JSONType, nullable=False),
        sa.Column("injection_flagged", sa.Boolean(), nullable=False),
        sa.Column("parse_method", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_uploaded_resumes_user_id", "uploaded_resumes", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_uploaded_resumes_user_id", table_name="uploaded_resumes")
    op.drop_table("uploaded_resumes")
