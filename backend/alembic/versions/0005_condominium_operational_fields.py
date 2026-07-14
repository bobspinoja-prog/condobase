"""add operational condominium fields

Revision ID: 0005_condominium_operational_fields
Revises: 0004_user_permission_overrides
Create Date: 2026-07-10 00:00:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0005_condominium_operational_fields"
down_revision = "0004_user_permission_overrides"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # This revision id (35 chars) exceeds Alembic's default alembic_version.version_num
    # column width (VARCHAR(32)), which breaks `alembic upgrade head` on any fresh
    # database the moment it reaches this migration. Widen the column first, before
    # Alembic's own bookkeeping tries to write this revision id into it. SQLite never
    # runs this migration chain (local/dev mode uses Base.metadata.create_all instead,
    # see backend/app/main.py::_ensure_sqlite_condominium_columns), so this only needs
    # to handle Postgres.
    if op.get_bind().dialect.name != "sqlite":
        op.alter_column(
            "alembic_version",
            "version_num",
            type_=sa.String(length=64),
            existing_type=sa.String(length=32),
        )

    op.add_column("condominiums", sa.Column("address", sa.String(length=200), nullable=True))
    op.add_column("condominiums", sa.Column("city", sa.String(length=100), nullable=True))
    op.add_column("condominiums", sa.Column("state", sa.String(length=2), nullable=True))
    op.add_column("condominiums", sa.Column("zip_code", sa.String(length=20), nullable=True))
    op.add_column("condominiums", sa.Column("phone", sa.String(length=40), nullable=True))
    op.add_column("condominiums", sa.Column("email", sa.String(length=255), nullable=True))
    op.add_column("condominiums", sa.Column("notes", sa.Text(), nullable=True))
    op.create_index("ix_condominiums_city", "condominiums", ["city"], unique=False)
    op.create_index("ix_condominiums_state", "condominiums", ["state"], unique=False)
    op.create_index("ix_condominiums_is_active", "condominiums", ["is_active"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_condominiums_is_active", table_name="condominiums")
    op.drop_index("ix_condominiums_state", table_name="condominiums")
    op.drop_index("ix_condominiums_city", table_name="condominiums")
    op.drop_column("condominiums", "notes")
    op.drop_column("condominiums", "email")
    op.drop_column("condominiums", "phone")
    op.drop_column("condominiums", "zip_code")
    op.drop_column("condominiums", "state")
    op.drop_column("condominiums", "city")
    op.drop_column("condominiums", "address")
