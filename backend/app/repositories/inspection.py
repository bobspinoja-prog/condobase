from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.condominium import Condominium
from app.models.inspection import Inspection
from app.models.unit import Unit


class InspectionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(
        self,
        unit_id: int | None = None,
        status: str | None = None,
        condominium_id: int | None = None,
        responsible_user_id: int | None = None,
        organization_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Inspection]:
        statement = (
            select(Inspection)
            .join(Inspection.unit)
            .join(Unit.condominium)
            .options(joinedload(Inspection.unit), joinedload(Inspection.items))
            .order_by(Inspection.inspected_at.desc())
            .offset(skip)
            .limit(limit)
        )
        if organization_id is not None:
            statement = statement.where(Condominium.organization_id == organization_id)
        if unit_id is not None:
            statement = statement.where(Inspection.unit_id == unit_id)
        if status is not None:
            statement = statement.where(Inspection.status == status)
        if condominium_id is not None:
            statement = statement.where(Unit.condominium_id == condominium_id)
        if responsible_user_id is not None:
            statement = statement.where(Inspection.responsible_user_id == responsible_user_id)
        return list(self.db.scalars(statement).unique().all())

    def get(self, inspection_id: int) -> Inspection | None:
        statement = (
            select(Inspection)
            .options(
                joinedload(Inspection.unit),
                joinedload(Inspection.items),
                joinedload(Inspection.photos),
            )
            .where(Inspection.id == inspection_id)
        )
        return self.db.scalars(statement).unique().one_or_none()

    def create(self, data: dict) -> Inspection:
        inspection = Inspection(**data)
        self.db.add(inspection)
        self.db.flush()
        return inspection

    def update(self, inspection: Inspection, data: dict) -> Inspection:
        for key, value in data.items():
            setattr(inspection, key, value)
        self.db.flush()
        return inspection
