from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.condominium import Condominium
from app.models.user import User
from app.repositories.condominium import CondominiumRepository
from app.repositories.organization import OrganizationRepository
from app.schemas.condominium import CondominiumCreate, CondominiumUpdate
from app.services.audit_service import AuditService
from app.utils.errors import AppError


class CondominiumService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = CondominiumRepository(db)
        self.organizations = OrganizationRepository(db)
        self.audit = AuditService(db)

    def list_condominiums(
        self,
        current_user: User,
        active_only: bool = False,
        skip: int = 0,
        limit: int = 100,
        organization_id: int | None = None,
    ) -> list[Condominium]:
        scoped_organization_id = self._visible_organization_id(current_user, organization_id)
        if scoped_organization_id is not None:
            return self.repository.list_by_organization(
                scoped_organization_id,
                active_only=active_only,
                skip=skip,
                limit=limit,
            )
        return self.repository.list(active_only=active_only, skip=skip, limit=limit)

    def get_condominium(self, condominium_id: int, current_user: User) -> Condominium:
        condominium = self.repository.get(condominium_id)
        if condominium is None:
            raise AppError(404, "Condominio nao encontrado.", "condominium_not_found")
        self._ensure_visible(condominium, current_user)
        return condominium

    def create_condominium(
        self,
        payload: CondominiumCreate,
        current_user: User,
        ip_address: str | None = None,
    ) -> Condominium:
        data = payload.model_dump()
        data = self._normalize_payload(data)
        data["organization_id"] = self._resolve_organization_id(data.get("organization_id"), current_user)
        if self.repository.get_by_name(data["name"], data["organization_id"]):
            raise AppError(409, "Ja existe um condominio com este nome.", "duplicate_condominium")

        try:
            condominium = self.repository.create(data)
            self.audit.log(
                "create",
                "condominium",
                condominium.id,
                current_user,
                {"after": self.audit.snapshot(condominium)},
                ip_address,
            )
            self.db.commit()
            self.db.refresh(condominium)
            return condominium
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe um condominio com este nome.", "duplicate_condominium") from exc

    def update_condominium(
        self,
        condominium_id: int,
        payload: CondominiumUpdate,
        current_user: User,
        ip_address: str | None = None,
    ) -> Condominium:
        condominium = self.repository.get(condominium_id)
        if condominium is None:
            raise AppError(404, "Condominio nao encontrado.", "condominium_not_found")
        self._ensure_visible(condominium, current_user)

        before = self.audit.snapshot(condominium)
        data = payload.model_dump(exclude_unset=True)
        if "organization_id" in data:
            data["organization_id"] = self._resolve_organization_id(data["organization_id"], current_user)
        data = self._normalize_payload(data, partial=True)
        if "name" in data and data["name"] is not None:
            organization_id = data.get("organization_id", condominium.organization_id)
            existing = self.repository.get_by_name(data["name"], organization_id)
            if existing and existing.id != condominium.id:
                raise AppError(409, "Ja existe um condominio com este nome.", "duplicate_condominium")

        try:
            updated = self.repository.update(condominium, data)
            self.audit.log_change("update", "condominium", updated.id, current_user, before, updated, ip_address)
            self.db.commit()
            self.db.refresh(updated)
            return updated
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe um condominio com este nome.", "duplicate_condominium") from exc

    def delete_condominium(self, condominium_id: int, current_user: User, ip_address: str | None = None) -> None:
        condominium = self.repository.get(condominium_id)
        if condominium is None:
            raise AppError(404, "Condominio nao encontrado.", "condominium_not_found")
        self._ensure_visible(condominium, current_user)

        before = self.audit.snapshot(condominium)
        updated = self.repository.soft_delete(condominium)
        self.audit.log_change("delete", "condominium", updated.id, current_user, before, updated, ip_address)
        self.db.commit()

    def _visible_organization_id(self, current_user: User, requested_id: int | None = None) -> int | None:
        if current_user.organization_id is not None:
            if requested_id is not None and requested_id != current_user.organization_id:
                raise AppError(403, "Nao e permitido acessar outra organizacao.", "forbidden_scope")
            return current_user.organization_id
        return requested_id

    def _resolve_organization_id(self, requested_id: int | None, current_user: User) -> int:
        organization_id = self._visible_organization_id(current_user, requested_id)
        organization = self.organizations.get(organization_id) if organization_id is not None else self.organizations.first_active()
        if organization is None or not organization.is_active:
            raise AppError(404, "Organizacao nao encontrada ou inativa.", "organization_not_found")
        return organization.id

    @staticmethod
    def _ensure_visible(condominium: Condominium, current_user: User) -> None:
        if current_user.organization_id is not None and condominium.organization_id != current_user.organization_id:
            raise AppError(403, "Nao e permitido acessar outra organizacao.", "forbidden_scope")

    @staticmethod
    def _normalize_payload(data: dict, partial: bool = False) -> dict:
        text_fields = ("name", "description", "address", "city", "state", "zip_code", "phone", "email", "notes")
        normalized = dict(data)
        for field in text_fields:
            if field not in normalized:
                continue
            value = normalized[field]
            if value is None:
                continue
            value = str(value).strip()
            normalized[field] = value or None
        if "name" in normalized and normalized["name"] is None and not partial:
            normalized["name"] = ""
        if normalized.get("state"):
            normalized["state"] = str(normalized["state"]).upper()
        return normalized
