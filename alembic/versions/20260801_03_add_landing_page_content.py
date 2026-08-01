"""Add landing-page content to Smart Links.

Revision ID: 20260801_03
Revises: 20260801_02
Create Date: 2026-08-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260801_03"
down_revision: str | Sequence[str] | None = "20260801_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "smart_links",
        sa.Column("name", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "smart_links",
        sa.Column("description", sa.Text(), nullable=True),
    )
    op.add_column(
        "smart_links",
        sa.Column("app_icon_url", sa.String(length=2048), nullable=True),
    )

    smart_links = sa.table(
        "smart_links",
        sa.column("slug", sa.String(length=100)),
        sa.column("name", sa.String(length=255)),
        sa.column("description", sa.Text()),
    )
    op.execute(
        smart_links.update().values(
            name=smart_links.c.slug,
            description=(
                sa.literal("Download the official ")
                + smart_links.c.slug
                + sa.literal(" mobile application for Android and iPhone.")
            ),
        )
    )

    with op.batch_alter_table("smart_links") as batch_op:
        batch_op.alter_column("name", nullable=False)
        batch_op.alter_column("description", nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("smart_links") as batch_op:
        batch_op.drop_column("app_icon_url")
        batch_op.drop_column("description")
        batch_op.drop_column("name")
