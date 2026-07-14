from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.inspection_item import InspectionItem


class InspectionItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_inspection(self, inspection_id: int) -> list[InspectionItem]:
        statement = select(InspectionItem).where(InspectionItem.inspection_id == inspection_id)
        return list(self.db.scalars(statement).all())

    def bulk_replace(self, inspection_id: int, items: list[dict]) -> list[InspectionItem]:
        self.db.execute(delete(InspectionItem).where(InspectionItem.inspection_id == inspection_id))
        created = [InspectionItem(inspection_id=inspection_id, **item) for item in items]
        self.db.add_all(created)
        self.db.flush()
        return created
