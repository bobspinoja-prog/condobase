from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.permissions import has_permission
from app.models.unit import Unit
from app.models.user import User
from app.repositories.condominium import CondominiumRepository
from app.repositories.unit import UnitRepository
from app.schemas.unit import UnitCreate, UnitUpdate
from app.services.audit_service import AuditService
from app.utils.errors import AppError


class UnitService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = UnitRepository(db)
        self.condominiums = CondominiumRepository(db)
        self.audit = AuditService(db)

    def list_units(
        self,
        current_user: User,
        skip: int = 0,
        limit: int = 100,
        condominium_id: int | None = None,
        status: str | None = None,
    ) -> list[Unit]:
        return self.repository.list(
            skip=skip,
            limit=limit,
            condominium_id=condominium_id,
            status=status,
            organization_id=current_user.organization_id,
        )

    def get_unit(self, unit_id: int, current_user: User | None = None) -> Unit:
        unit = self.repository.get(unit_id)
        if unit is None:
            raise AppError(404, "Unidade nao encontrada.", "unit_not_found")
        if current_user is not None:
            self._ensure_unit_visible(unit, current_user)
        return unit

    def search_units(self, current_user: User, **filters) -> list[Unit]:
        filters["organization_id"] = current_user.organization_id
        return self.repository.search(**filters)

    def create_unit(self, payload: UnitCreate, current_user: User, ip_address: str | None = None) -> Unit:
        data = self._normalize(payload.model_dump())
        self._ensure_condominium_exists(data["condominium_id"], current_user)
        self._ensure_no_duplicate(data["condominium_id"], data["block_letter"], data["lot_number"])
        data["created_by_id"] = current_user.id
        data["updated_by_id"] = current_user.id

        try:
            unit = self.repository.create(data)
            self.audit.log(
                "create",
                "unit",
                unit.id,
                current_user,
                {"after": self.audit.snapshot(unit)},
                ip_address,
            )
            self.db.commit()
            self.db.refresh(unit)
            return unit
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe unidade com este condominio, quadra e lote.", "duplicate_unit") from exc

    def update_unit(
        self,
        unit_id: int,
        payload: UnitUpdate,
        current_user: User,
        ip_address: str | None = None,
    ) -> Unit:
        unit = self.get_unit(unit_id, current_user)
        before = self.audit.snapshot(unit)
        data = self._normalize(payload.model_dump(exclude_unset=True))
        self._ensure_update_allowed(data, current_user)

        condominium_id = data.get("condominium_id", unit.condominium_id)
        block_letter = data.get("block_letter", unit.block_letter)
        lot_number = data.get("lot_number", unit.lot_number)

        self._ensure_condominium_exists(condominium_id, current_user)
        self._ensure_no_duplicate(condominium_id, block_letter, lot_number, exclude_id=unit.id)
        data["updated_by_id"] = current_user.id

        try:
            updated = self.repository.update(unit, data)
            self.audit.log_change("update", "unit", updated.id, current_user, before, updated, ip_address)
            self.db.commit()
            self.db.refresh(updated)
            return updated
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(409, "Ja existe unidade com este condominio, quadra e lote.", "duplicate_unit") from exc

    def delete_unit(self, unit_id: int, current_user: User, ip_address: str | None = None) -> None:
        unit = self.get_unit(unit_id, current_user)
        before = self.audit.snapshot(unit)
        deleted = self.repository.soft_delete(unit)
        self.audit.log_change("delete", "unit", unit_id, current_user, before, deleted, ip_address)
        self.db.commit()

    def _ensure_condominium_exists(self, condominium_id: int, current_user: User) -> None:
        condominium = self.condominiums.get(condominium_id)
        if condominium is None or not condominium.is_active:
            raise AppError(404, "Condominio nao encontrado ou inativo.", "condominium_not_found")
        if current_user.organization_id is not None and condominium.organization_id != current_user.organization_id:
            raise AppError(403, "Nao e permitido usar condominio de outra organizacao.", "forbidden_scope")

    def _ensure_no_duplicate(
        self,
        condominium_id: int,
        block_letter: str,
        lot_number: str,
        exclude_id: int | None = None,
    ) -> None:
        duplicate = self.repository.find_duplicate(condominium_id, block_letter, lot_number, exclude_id=exclude_id)
        if duplicate is not None:
            raise AppError(409, "Ja existe unidade com este condominio, quadra e lote.", "duplicate_unit")

    @staticmethod
    def _normalize(data: dict) -> dict:
        normalized = {}
        for key, value in data.items():
            if isinstance(value, str):
                value = value.strip()
                if value == "":
                    value = None
            normalized[key] = value
        if normalized.get("block_letter"):
            normalized["block_letter"] = normalized["block_letter"].upper()
        if normalized.get("lot_number"):
            normalized["lot_number"] = normalized["lot_number"].upper()
        return normalized

    @staticmethod
    def _audit_details(unit: Unit) -> dict:
        return {
            "condominium_id": unit.condominium_id,
            "block_letter": unit.block_letter,
            "lot_number": unit.lot_number,
            "status": unit.status,
        }

    @staticmethod
    def _ensure_update_allowed(data: dict, current_user: User) -> None:
        if has_permission(current_user, "units.edit"):
            return

        field_permissions = {
            "street_name": "units.update_address",
            "house_number": "units.update_address",
            "resident_name": "units.update_resident",
            "phone": "units.update_resident",
            "email": "units.update_resident",
            "owner_name": "units.update_owner",
            "landlord_name": "units.update_landlord",
        }
        denied = [
            field
            for field in data
            if field != "updated_by_id" and not has_permission(current_user, field_permissions.get(field, "units.edit"))
        ]
        if denied:
            raise AppError(403, "Permissao insuficiente para alterar estes campos da unidade.", "forbidden")

    @staticmethod
    def _ensure_unit_visible(unit: Unit, current_user: User) -> None:
        if (
            current_user.organization_id is not None
            and unit.condominium is not None
            and unit.condominium.organization_id != current_user.organization_id
        ):
            raise AppError(403, "Nao e permitido acessar unidade de outra organizacao.", "forbidden_scope")
