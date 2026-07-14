"""add release 1.0 operational indexes

Revision ID: 0003_release_1_0_indexes
Revises: 0002_add_em_obra_unit_status
Create Date: 2026-07-06 00:00:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "0003_release_1_0_indexes"
down_revision = "0002_add_em_obra_unit_status"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_audit_logs_user_created", "audit_logs", ["user_id", "created_at"], unique=False)
    op.create_index("ix_audit_logs_action_created", "audit_logs", ["action", "created_at"], unique=False)
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_entity", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action_created", table_name="audit_logs")
    op.drop_index("ix_audit_logs_user_created", table_name="audit_logs")
