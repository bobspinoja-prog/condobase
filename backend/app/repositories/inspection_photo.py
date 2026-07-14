from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inspection_photo import InspectionPhoto


class InspectionPhotoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_inspection(self, inspection_id: int) -> list[InspectionPhoto]:
        statement = (
            select(InspectionPhoto)
            .where(InspectionPhoto.inspection_id == inspection_id)
            .order_by(InspectionPhoto.created_at)
        )
        return list(self.db.scalars(statement).all())

    def get(self, photo_id: int) -> InspectionPhoto | None:
        return self.db.scalar(select(InspectionPhoto).where(InspectionPhoto.id == photo_id))

    def create(self, data: dict) -> InspectionPhoto:
        photo = InspectionPhoto(**data)
        self.db.add(photo)
        self.db.flush()
        return photo

    def delete(self, photo: InspectionPhoto) -> None:
        self.db.delete(photo)
        self.db.flush()
