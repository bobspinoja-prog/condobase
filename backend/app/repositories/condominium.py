from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.condominium import Condominium


class CondominiumRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self, active_only: bool = False, skip: int = 0, limit: int = 100) -> list[Condominium]:
        statement = select(Condominium).order_by(Condominium.name).offset(skip).limit(limit)
        if active_only:
            statement = statement.where(Condominium.is_active.is_(True))
        return list(self.db.scalars(statement).all())

    def list_by_organization(
        self,
        organization_id: int,
        active_only: bool = False,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Condominium]:
        statement = (
            select(Condominium)
            .where(Condominium.organization_id == organization_id)
            .order_by(Condominium.name)
            .offset(skip)
            .limit(limit)
        )
        if active_only:
            statement = statement.where(Condominium.is_active.is_(True))
        return list(self.db.scalars(statement).all())

    def get(self, condominium_id: int) -> Condominium | None:
        return self.db.get(Condominium, condominium_id)

    def get_by_name(self, name: str, organization_id: int | None = None) -> Condominium | None:
        statement = select(Condominium).where(Condominium.name == name.strip())
        if organization_id is not None:
            statement = statement.where(Condominium.organization_id == organization_id)
        return self.db.scalar(statement)

    def create(self, data: dict) -> Condominium:
        condominium = Condominium(**data)
        self.db.add(condominium)
        self.db.flush()
        return condominium

    def update(self, condominium: Condominium, data: dict) -> Condominium:
        for key, value in data.items():
            setattr(condominium, key, value)
        self.db.flush()
        return condominium

    def soft_delete(self, condominium: Condominium) -> Condominium:
        condominium.is_active = False
        self.db.flush()
        return condominium
