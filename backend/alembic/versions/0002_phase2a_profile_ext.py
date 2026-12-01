"""Phase 2A: Master profile extensions (preferences, internships, skill_type, achievements, languages).

Revision ID: 0002_phase2a_profile_ext
Revises: 0001_phase1_foundation
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.types import JSONType

revision: str = "0002_phase2a_profile_ext"
down_revision: str | Sequence[str] | None = "0001_phase1_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column(
            "career_preferences_json",
            JSONType,
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )
    op.add_column(
        "profile_skills",
        sa.Column(
            "skill_type",
            sa.String(length=20),
            nullable=False,
            server_default="technical",
        ),
    )
    op.add_column(
        "experiences",
        sa.Column(
            "entry_type",
            sa.String(length=30),
            nullable=False,
            server_default="full_time",
        ),
    )
    op.add_column(
        "experiences",
        sa.Column(
            "is_internship",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.create_table(
        "achievements",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "profile_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("issuer_or_context", sa.String(length=160), nullable=False),
        sa.Column("date_label", sa.String(length=60), nullable=False),
        sa.Column("description_md", sa.Text(), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
    )
    op.create_index("ix_achievements_profile_id", "achievements", ["profile_id"], unique=False)

    op.create_table(
        "profile_languages",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "profile_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("proficiency", sa.String(length=40), nullable=False),
        sa.UniqueConstraint("profile_id", "name", name="uq_profile_languages_name"),
    )
    op.create_index(
        "ix_profile_languages_profile_id", "profile_languages", ["profile_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_profile_languages_profile_id", table_name="profile_languages")
    op.drop_table("profile_languages")
    op.drop_index("ix_achievements_profile_id", table_name="achievements")
    op.drop_table("achievements")
    op.drop_column("experiences", "is_internship")
    op.drop_column("experiences", "entry_type")
    op.drop_column("profile_skills", "skill_type")
    op.drop_column("profiles", "career_preferences_json")
