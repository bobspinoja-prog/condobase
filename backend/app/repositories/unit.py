from __future__ import annotations

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.condominium import Condominium
from app.models.unit import Unit


class UnitRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(
        self,
        skip: int = 0,
        limit: int = 100,
        condominium_id: int | None = None,
        status: str | None = None,
        organization_id: int | None = None,
    ) -> list[Unit]:
        statement = (
            select(Unit)
            .join(Unit.condominium)
            .options(joinedload(Unit.condominium))
            .where(Unit.deleted_at.is_(None))
            .order_by(Unit.condominium_id, Unit.block_letter, Unit.lot_number)
            .offset(skip)
            .limit(limit)
        )
        if organization_id is not None:
            statement = statement.where(Condominium.organization_id == organization_id)
        if condominium_id is not None:
            statement = statement.where(Unit.condominium_id == condominium_id)
        if status is not None:
            statement = statement.where(Unit.status == status)
        return list(self.db.scalars(statement).all())

    def get(self, unit_id: int) -> Unit | None:
        statement = select(Unit).options(joinedload(Unit.condominium)).where(Unit.id == unit_id, Unit.deleted_at.is_(None))
        return self.db.scalar(statement)

    def find_duplicate(
        self,
        condominium_id: int,
        block_letter: str,
        lot_number: str,
        exclude_id: int | None = None,
    ) -> Unit | None:
        statement = select(Unit).where(
            Unit.condominium_id == condominium_id,
            func.lower(Unit.block_letter) == block_letter.casefold(),
            func.lower(Unit.lot_number) == lot_number.casefold(),
            Unit.deleted_at.is_(None),
        )
        if exclude_id is not None:
            statement = statement.where(Unit.id != exclude_id)
        return self.db.scalar(statement)

    def search(
        self,
        q: str | None = None,
        condominium: str | None = None,
        block_letter: str | None = None,
        lot_number: str | None = None,
        street_name: str | None = None,
        house_number: str | None = None,
        resident_name: str | None = None,
        owner_name: str | None = None,
        landlord_name: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        notes: str | None = None,
        status: str | None = None,
        organization_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Unit]:
        statement = (
            select(Unit)
            .join(Unit.condominium)
            .options(joinedload(Unit.condominium))
            .where(Unit.deleted_at.is_(None))
            .order_by(Condominium.name, Unit.block_letter, Unit.lot_number)
            .offset(skip)
            .limit(limit)
        )

        if organization_id is not None:
            statement = statement.where(Condominium.organization_id == organization_id)

        if q:
            pattern = f"%{q.strip()}%"
            statement = statement.where(
                or_(
                    Condominium.name.ilike(pattern),
                    Unit.block_letter.ilike(pattern),
                    Unit.lot_number.ilike(pattern),
                    func.concat(Unit.block_letter, " ", Unit.lot_number).ilike(pattern),
                    func.concat(Unit.block_letter, "-", Unit.lot_number).ilike(pattern),
                    Unit.street_name.ilike(pattern),
                    cast(Unit.house_number, String).ilike(pattern),
                    Unit.resident_name.ilike(pattern),
                    Unit.owner_name.ilike(pattern),
                    Unit.landlord_name.ilike(pattern),
                    Unit.phone.ilike(pattern),
                    Unit.email.ilike(pattern),
                    Unit.notes.ilike(pattern),
                    Unit.status.ilike(pattern),
                )
            )

        filters = {
            Condominium.name: condominium,
            Unit.block_letter: block_letter,
            Unit.lot_number: lot_number,
            Unit.street_name: street_name,
            Unit.house_number: house_number,
            Unit.resident_name: resident_name,
            Unit.owner_name: owner_name,
            Unit.landlord_name: landlord_name,
            Unit.phone: phone,
            Unit.email: email,
            Unit.notes: notes,
        }
        for column, value in filters.items():
            if value:
                statement = statement.where(column.ilike(f"%{value.strip()}%"))
        if status:
            statement = statement.where(Unit.status == status)

        return list(self.db.scalars(statement).all())

    def create(self, data: dict) -> Unit:
        unit = Unit(**data)
        self.db.add(unit)
        self.db.flush()
        return unit

    def update(self, unit: Unit, data: dict) -> Unit:
        for key, value in data.items():
            setattr(unit, key, value)
        self.db.flush()
        return unit

    def soft_delete(self, unit: Unit) -> Unit:
        from datetime import UTC, datetime

        unit.deleted_at = datetime.now(UTC)
        self.db.flush()
        return unit
