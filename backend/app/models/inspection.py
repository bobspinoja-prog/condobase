from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.organization import new_public_id

INSPECTION_STATUS_VALUES = (
    "rascunho",
    "notificacao_gerada",
    "enviada",
    "aguardando_regularizacao",
    "regularizada",
    "reincidente",
    "arquivada",
)


class Inspection(Base):
    __tablename__ = "inspections"
    __table_args__ = (
        CheckConstraint(
            "status in ('rascunho', 'notificacao_gerada', 'enviada', 'aguardando_regularizacao', "
            "'regularizada', 'reincidente', 'arquivada')",
            name="ck_inspections_status",
        ),
        Index("ix_inspections_unit_id", "unit_id"),
        Index("ix_inspections_status", "status"),
        Index("ix_inspections_responsible_user_id", "responsible_user_id"),
        Index("ix_inspections_inspected_at", "inspected_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    public_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        unique=True,
        index=True,
        default=new_public_id,
    )
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id", ondelete="CASCADE"), nullable=False)
    unit_snapshot_label: Mapped[str] = mapped_column(String(240), nullable=False)
    responsible_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="rascunho")
    inspected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    unit = relationship("Unit", back_populates="inspections")
    responsible_user = relationship("User", foreign_keys=[responsible_user_id])
    created_by = relationship("User", foreign_keys=[created_by_id])
    updated_by = relationship("User", foreign_keys=[updated_by_id])
    items = relationship("InspectionItem", back_populates="inspection", cascade="all, delete-orphan")
    photos = relationship("InspectionPhoto", back_populates="inspection", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="inspection", cascade="all, delete-orphan")
