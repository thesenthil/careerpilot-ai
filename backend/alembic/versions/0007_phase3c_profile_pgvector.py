"""Phase 3C: Add 384-dim pgvector embedding on profiles and HNSW index on job_postings.

Revision ID: 0007_phase3c_profile_pgvector
Revises: 0006_phase3a_jobs_jd
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import Vector384Type

revision: str = "0007_phase3c_profile_pgvector"
down_revision: str | Sequence[str] | None = "0006_phase3a_jobs_jd"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("profiles", sa.Column("embedding", Vector384Type, nullable=True))
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_job_postings_embedding_hnsw "
            "ON job_postings USING hnsw (embedding vector_cosine_ops)"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_job_postings_embedding_hnsw")
    op.drop_column("profiles", "embedding")
