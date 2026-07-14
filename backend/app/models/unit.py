from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.organization import new_public_id

UNIT_STATUS_VALUES = ("ativo", "inativo", "alugado", "vazio", "reservado", "em_obra", "em_revisao")


class Unit(Base):
    __tablename__ = "units"
    __table_args__ = (
        UniqueConstraint("condominium_id", "block_letter", "lot_number", name="uq_units_condominium_block_lot"),
        CheckConstraint(
            "status in ('ativo', 'inativo', 'alugado', 'vazio', 'reservado', 'em_obra', 'em_revisao')",
            name="ck_units_status",
        ),
        Index("ix_units_block_lot", "block_letter", "lot_number"),
        Index("ix_units_resident_name", "resident_name"),
        Index("ix_units_owner_name", "owner_name"),
        Index("ix_units_phone", "phone"),
        Index("ix_units_email", "email"),
        Index("ix_units_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    public_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        unique=True,
        index=True,
        default=new_public_id,
    )
    condominium_id: Mapped[int] = mapped_column(ForeignKey("condominiums.id", ondelete="CASCADE"), nullable=False)
    block_letter: Mapped[str] = mapped_column(String(30), nullable=False)
    lot_number: Mapped[str] = mapped_column(String(30), nullable=False)
    street_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    house_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    resident_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    owner_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    landlord_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ativo")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    condominium = relationship("Condominium", back_populates="units")
    created_by = relationship("User", back_populates="units_created", foreign_keys=[created_by_id])
    updated_by = relationship("User", back_populates="units_updated", foreign_keys=[updated_by_id])
    inspections = relationship("Inspection", back_populates="unit", cascade="all, delete-orphan")

    @property
    def condominium_name(self) -> str | None:
        return self.condominium.name if self.condominium else None
