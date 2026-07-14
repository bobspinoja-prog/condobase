from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inspection import Inspection
from app.models.notification import Notification


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_inspection(self, inspection_id: int) -> list[Notification]:
        statement = (
            select(Notification)
            .where(Notification.inspection_id == inspection_id)
            .order_by(Notification.created_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def list_for_unit(self, unit_id: int) -> list[Notification]:
        statement = (
            select(Notification)
            .join(Inspection, Notification.inspection_id == Inspection.id)
            .where(Inspection.unit_id == unit_id)
            .order_by(Notification.created_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def create(self, data: dict) -> Notification:
        notification = Notification(**data)
        self.db.add(notification)
        self.db.flush()
        return notification
