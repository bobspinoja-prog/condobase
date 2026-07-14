from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.organization import Organization


class OrganizationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self, active_only: bool = False, skip: int = 0, limit: int = 100) -> list[Organization]:
        statement = select(Organization).order_by(Organization.name).offset(skip).limit(limit)
        if active_only:
            statement = statement.where(Organization.is_active.is_(True))
        return list(self.db.scalars(statement).all())

    def get(self, organization_id: int) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def get_by_name(self, name: str) -> Organization | None:
        statement = select(Organization).where(Organization.name == name.strip())
        return self.db.scalar(statement)

    def first_active(self) -> Organization | None:
        statement = select(Organization).where(Organization.is_active.is_(True)).order_by(Organization.id).limit(1)
        return self.db.scalar(statement)

    def has_any(self) -> bool:
        return self.db.scalar(select(Organization.id).limit(1)) is not None

    def create(self, data: dict) -> Organization:
        organization = Organization(**data)
        self.db.add(organization)
        self.db.flush()
        return organization

    def update(self, organization: Organization, data: dict) -> Organization:
        for key, value in data.items():
            setattr(organization, key, value)
        self.db.flush()
        return organization

    def soft_delete(self, organization: Organization) -> Organization:
        organization.is_active = False
        self.db.flush()
        return organization
