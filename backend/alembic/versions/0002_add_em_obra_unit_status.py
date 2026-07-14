"""add em_obra unit status

Revision ID: 0002_add_em_obra_unit_status
Revises: 0001_initial
Create Date: 2026-07-03 00:00:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "0002_add_em_obra_unit_status"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


NEW_STATUS_CHECK = "status in ('ativo', 'inativo', 'alugado', 'vazio', 'reservado', 'em_obra', 'em_revisao')"
OLD_STATUS_CHECK = "status in ('ativo', 'inativo', 'alugado', 'vazio', 'reservado', 'em_revisao')"


def upgrade() -> None:
    op.drop_constraint("ck_units_status", "units", type_="check")
    op.create_check_constraint("ck_units_status", "units", NEW_STATUS_CHECK)


def downgrade() -> None:
    op.execute("update units set status = 'em_revisao' where status = 'em_obra'")
    op.drop_constraint("ck_units_status", "units", type_="check")
    op.create_check_constraint("ck_units_status", "units", OLD_STATUS_CHECK)
