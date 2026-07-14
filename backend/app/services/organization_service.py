from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.user import User
from app.repositories.organization import OrganizationRepository
from app.schemas.organization import OrganizationCreate, OrganizationUpdate
from app.services.audit_service import AuditService
from app.utils.errors import AppError


class OrganizationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = OrganizationRepository(db)
        self.audit = AuditService(db)

    def list_organizations(self, active_only: bool = False, skip: int = 0, limit: int = 100) -> list[Organization]:
        return self.repository.list(active_only=active_only, skip=skip, limit=limit)

    def get_organization(self, organization_id: int) -> Organization:
        organization = self.repository.get(organization_id)
        if organization is None:
            raise AppError(404, "Organizacao nao encontrada.", "organization_not_found")
        return organization

    def create_organization(
        self,
        payload: OrganizationCreate,
        current_user: User,
        ip_address: str | None = None,
    ) -> Organization:
        data = payload.model_dump()
        data["name"] = data["name"].strip()
        if self.repository.get_by_name(data["name"]):
            raise AppError(409, "Ja existe uma organizacao com este nome.", "duplicate_organization")

        try:
            organization = self.repository.create(data)
            self.audit.log(
                "create",
                "organization",
                organization.id,
                current_user,
                {"after": self.audit.snapshot(organization)},
                ip_address,
            )
            self.db.commit()
            self.db.refresh(organization)
            return organization
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe uma organizacao com este nome.", "duplicate_organization") from exc

    def update_organization(
        self,
        organization_id: int,
        payload: OrganizationUpdate,
        current_user: User,
        ip_address: str | None = None,
    ) -> Organization:
        organization = self.repository.get(organization_id)
        if organization is None:
            raise AppError(404, "Organizacao nao encontrada.", "organization_not_found")

        before = self.audit.snapshot(organization)
        data = payload.model_dump(exclude_unset=True)
        if "name" in data and data["name"] is not None:
            data["name"] = data["name"].strip()
            existing = self.repository.get_by_name(data["name"])
            if existing and existing.id != organization.id:
                raise AppError(409, "Ja existe uma organizacao com este nome.", "duplicate_organization")

        try:
            updated = self.repository.update(organization, data)
            self.audit.log_change("update", "organization", updated.id, current_user, before, updated, ip_address)
            self.db.commit()
            self.db.refresh(updated)
            return updated
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe uma organizacao com este nome.", "duplicate_organization") from exc

    def delete_organization(self, organization_id: int, current_user: User, ip_address: str | None = None) -> None:
        organization = self.repository.get(organization_id)
        if organization is None:
            raise AppError(404, "Organizacao nao encontrada.", "organization_not_found")
        if current_user.organization_id == organization_id:
            raise AppError(400, "Nao e permitido desativar a propria organizacao.", "self_organization_delete")

        before = self.audit.snapshot(organization)
        updated = self.repository.soft_delete(organization)
        self.audit.log_change("delete", "organization", updated.id, current_user, before, updated, ip_address)
        self.db.commit()
