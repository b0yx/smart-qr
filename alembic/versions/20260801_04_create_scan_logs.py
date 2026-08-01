"""Create scan logs for Smart Link analytics.

Revision ID: 20260801_04
Revises: 20260801_03
Create Date: 2026-08-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260801_04"
down_revision: str | Sequence[str] | None = "20260801_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "scan_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("smart_link_id", sa.Integer(), nullable=False),
        sa.Column("device_type", sa.String(length=16), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("referer", sa.Text(), nullable=True),
        sa.Column(
            "scanned_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["smart_link_id"],
            ["smart_links.id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "device_type IN ('android', 'ios')",
            name="ck_scan_logs_device_type",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_scan_logs_device_type",
        "scan_logs",
        ["device_type"],
        unique=False,
    )
    op.create_index(
        "ix_scan_logs_smart_link_scanned_at",
        "scan_logs",
        ["smart_link_id", "scanned_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_scan_logs_smart_link_scanned_at",
        table_name="scan_logs",
    )
    op.drop_index("ix_scan_logs_device_type", table_name="scan_logs")
    op.drop_table("scan_logs")
