"""Persist admin settings and enforce unique application names.

Revision ID: 20260801_05
Revises: 20260801_04
Create Date: 2026-08-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260801_05"
down_revision: str | Sequence[str] | None = "20260801_04"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    _make_existing_names_unique()
    op.create_index(
        "uq_smart_links_name_lower",
        "smart_links",
        [sa.text("lower(name)")],
        unique=True,
    )
    op.create_table(
        "admin_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("company_logo_url", sa.String(length=2048), nullable=True),
        sa.Column("default_qr_size", sa.Integer(), nullable=False),
        sa.Column("qr_error_correction", sa.String(length=1), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("id = 1", name="ck_admin_settings_singleton"),
        sa.CheckConstraint(
            "default_qr_size IN (256, 320, 512, 1024)",
            name="ck_admin_settings_qr_size",
        ),
        sa.CheckConstraint(
            "qr_error_correction IN ('L', 'M', 'Q', 'H')",
            name="ck_admin_settings_error_correction",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        sa.text(
            "INSERT INTO admin_settings "
            "(id, company_name, company_logo_url, default_qr_size, "
            "qr_error_correction) "
            "VALUES (1, 'Company', NULL, 320, 'H')"
        )
    )


def downgrade() -> None:
    op.drop_table("admin_settings")
    op.drop_index("uq_smart_links_name_lower", table_name="smart_links")


def _make_existing_names_unique() -> None:
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT id, name FROM smart_links ORDER BY id")
    ).mappings()
    used_names: set[str] = set()
    for row in rows:
        name = row["name"]
        candidate = name
        suffix_number = 0
        while candidate.casefold() in used_names:
            suffix_number += 1
            extra = f"-{suffix_number}" if suffix_number > 1 else ""
            suffix = f" ({row['id']}{extra})"
            candidate = f"{name[: 255 - len(suffix)]}{suffix}"
        if candidate != name:
            connection.execute(
                sa.text("UPDATE smart_links SET name = :name WHERE id = :id"),
                {"name": candidate, "id": row["id"]},
            )
        used_names.add(candidate.casefold())
