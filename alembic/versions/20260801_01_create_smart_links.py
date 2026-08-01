"""Create the smart_links table.

Revision ID: 20260801_01
Revises:
Create Date: 2026-08-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260801_01"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "smart_links",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("android_url", sa.String(length=2048), nullable=False),
        sa.Column("ios_url", sa.String(length=2048), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_smart_links_slug",
        "smart_links",
        ["slug"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_smart_links_slug", table_name="smart_links")
    op.drop_table("smart_links")
