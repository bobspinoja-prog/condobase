"""add fiscalizacao (inspection) module tables

Revision ID: 0006_inspection_module
Revises: 0005_condominium_operational_fields
Create Date: 2026-07-13 00:00:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0006_inspection_module"
down_revision = "0005_condominium_operational_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "irregularity_rules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("public_id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("base_normativa", sa.String(length=300), nullable=True),
        sa.Column("origem_normativa", sa.String(length=200), nullable=True),
        sa.Column("notification_template", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("updated_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_irregularity_rules_id"), "irregularity_rules", ["id"], unique=False)
    op.create_index(op.f("ix_irregularity_rules_public_id"), "irregularity_rules", ["public_id"], unique=True)
    op.create_index(op.f("ix_irregularity_rules_organization_id"), "irregularity_rules", ["organization_id"], unique=False)
    op.create_index("ix_irregularity_rules_category", "irregularity_rules", ["category"], unique=False)
    op.create_index("ix_irregularity_rules_is_active", "irregularity_rules", ["is_active"], unique=False)

    op.create_table(
        "inspections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("public_id", sa.String(length=36), nullable=False),
        sa.Column("unit_id", sa.Integer(), nullable=False),
        sa.Column("unit_snapshot_label", sa.String(length=240), nullable=False),
        sa.Column("responsible_user_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="rascunho"),
        sa.Column("inspected_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("observations", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("updated_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status in ('rascunho', 'notificacao_gerada', 'enviada', 'aguardando_regularizacao', "
            "'regularizada', 'reincidente', 'arquivada')",
            name="ck_inspections_status",
        ),
        sa.ForeignKeyConstraint(["unit_id"], ["units.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["responsible_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_inspections_id"), "inspections", ["id"], unique=False)
    op.create_index(op.f("ix_inspections_public_id"), "inspections", ["public_id"], unique=True)
    op.create_index("ix_inspections_unit_id", "inspections", ["unit_id"], unique=False)
    op.create_index("ix_inspections_status", "inspections", ["status"], unique=False)
    op.create_index("ix_inspections_responsible_user_id", "inspections", ["responsible_user_id"], unique=False)
    op.create_index("ix_inspections_inspected_at", "inspections", ["inspected_at"], unique=False)

    op.create_table(
        "inspection_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("inspection_id", sa.Integer(), nullable=False),
        sa.Column("irregularity_rule_id", sa.Integer(), nullable=True),
        sa.Column("rule_title_snapshot", sa.String(length=200), nullable=False),
        sa.Column("rule_category_snapshot", sa.String(length=80), nullable=False),
        sa.Column("rule_base_normativa_snapshot", sa.String(length=300), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["inspection_id"], ["inspections.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["irregularity_rule_id"], ["irregularity_rules.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("inspection_id", "irregularity_rule_id", name="uq_inspection_items_inspection_rule"),
    )
    op.create_index(op.f("ix_inspection_items_id"), "inspection_items", ["id"], unique=False)
    op.create_index("ix_inspection_items_inspection_id", "inspection_items", ["inspection_id"], unique=False)

    op.create_table(
        "inspection_photos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("public_id", sa.String(length=36), nullable=False),
        sa.Column("inspection_id", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("uploaded_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["inspection_id"], ["inspections.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_inspection_photos_id"), "inspection_photos", ["id"], unique=False)
    op.create_index(op.f("ix_inspection_photos_public_id"), "inspection_photos", ["public_id"], unique=True)
    op.create_index("ix_inspection_photos_inspection_id", "inspection_photos", ["inspection_id"], unique=False)

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("public_id", sa.String(length=36), nullable=False),
        sa.Column("inspection_id", sa.Integer(), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("recipient_summary", sa.String(length=300), nullable=True),
        sa.Column("photo_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("generated_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["inspection_id"], ["inspections.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["generated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_notifications_id"), "notifications", ["id"], unique=False)
    op.create_index(op.f("ix_notifications_public_id"), "notifications", ["public_id"], unique=True)
    op.create_index("ix_notifications_inspection_id", "notifications", ["inspection_id"], unique=False)
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_notifications_created_at", table_name="notifications")
    op.drop_index("ix_notifications_inspection_id", table_name="notifications")
    op.drop_index(op.f("ix_notifications_public_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_id"), table_name="notifications")
    op.drop_table("notifications")

    op.drop_index("ix_inspection_photos_inspection_id", table_name="inspection_photos")
    op.drop_index(op.f("ix_inspection_photos_public_id"), table_name="inspection_photos")
    op.drop_index(op.f("ix_inspection_photos_id"), table_name="inspection_photos")
    op.drop_table("inspection_photos")

    op.drop_index("ix_inspection_items_inspection_id", table_name="inspection_items")
    op.drop_index(op.f("ix_inspection_items_id"), table_name="inspection_items")
    op.drop_table("inspection_items")

    op.drop_index("ix_inspections_inspected_at", table_name="inspections")
    op.drop_index("ix_inspections_responsible_user_id", table_name="inspections")
    op.drop_index("ix_inspections_status", table_name="inspections")
    op.drop_index("ix_inspections_unit_id", table_name="inspections")
    op.drop_index(op.f("ix_inspections_public_id"), table_name="inspections")
    op.drop_index(op.f("ix_inspections_id"), table_name="inspections")
    op.drop_table("inspections")

    op.drop_index("ix_irregularity_rules_is_active", table_name="irregularity_rules")
    op.drop_index("ix_irregularity_rules_category", table_name="irregularity_rules")
    op.drop_index(op.f("ix_irregularity_rules_organization_id"), table_name="irregularity_rules")
    op.drop_index(op.f("ix_irregularity_rules_public_id"), table_name="irregularity_rules")
    op.drop_index(op.f("ix_irregularity_rules_id"), table_name="irregularity_rules")
    op.drop_table("irregularity_rules")
