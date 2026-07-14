from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class InspectionItem(Base):
    __tablename__ = "inspection_items"
    __table_args__ = (
        UniqueConstraint("inspection_id", "irregularity_rule_id", name="uq_inspection_items_inspection_rule"),
        Index("ix_inspection_items_inspection_id", "inspection_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False)
    irregularity_rule_id: Mapped[int | None] = mapped_column(
        ForeignKey("irregularity_rules.id", ondelete="SET NULL"), nullable=True
    )
    rule_title_snapshot: Mapped[str] = mapped_column(String(200), nullable=False)
    rule_category_snapshot: Mapped[str] = mapped_column(String(80), nullable=False)
    rule_base_normativa_snapshot: Mapped[str | None] = mapped_column(String(300), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    inspection = relationship("Inspection", back_populates="items")
    irregularity_rule = relationship("IrregularityRule")
