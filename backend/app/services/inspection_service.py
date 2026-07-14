from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.inspection import Inspection
from app.models.unit import Unit
from app.models.user import User
from app.repositories.inspection import InspectionRepository
from app.repositories.inspection_item import InspectionItemRepository
from app.repositories.irregularity_rule import IrregularityRuleRepository
from app.repositories.unit import UnitRepository
from app.services.audit_service import AuditService
from app.utils.errors import AppError

ALLOWED_STATUS_TRANSITIONS: dict[str, frozenset[str]] = {
    "rascunho": frozenset({"notificacao_gerada", "arquivada"}),
    "notificacao_gerada": frozenset({"enviada", "arquivada"}),
    "enviada": frozenset({"aguardando_regularizacao", "arquivada"}),
    "aguardando_regularizacao": frozenset({"regularizada", "reincidente", "arquivada"}),
    "reincidente": frozenset({"aguardando_regularizacao", "regularizada", "arquivada"}),
    "regularizada": frozenset({"arquivada"}),
    "arquivada": frozenset(),
}


class InspectionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = InspectionRepository(db)
        self.units = UnitRepository(db)
        self.rules = IrregularityRuleRepository(db)
        self.items = InspectionItemRepository(db)
        self.audit = AuditService(db)

    def list_inspections(
        self,
        current_user: User,
        unit_id: int | None = None,
        status: str | None = None,
        condominium_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Inspection]:
        return self.repository.list(
            unit_id=unit_id,
            status=status,
            condominium_id=condominium_id,
            organization_id=current_user.organization_id,
            skip=skip,
            limit=limit,
        )

    def get_inspection(self, inspection_id: int, current_user: User) -> Inspection:
        inspection = self.repository.get(inspection_id)
        if inspection is None:
            raise AppError(404, "Fiscalizacao nao encontrada.", "inspection_not_found")
        self._ensure_visible(inspection, current_user)
        return inspection

    def create_inspection(self, payload: dict, current_user: User, ip_address: str | None = None) -> Inspection:
        unit = self.units.get(payload["unit_id"])
        if unit is None:
            raise AppError(404, "Unidade nao encontrada.", "unit_not_found")
        self._ensure_unit_visible(unit, current_user)

        item_inputs = payload.pop("items", []) or []
        resolved_items = self._resolve_items(item_inputs, current_user)

        data = {
            "unit_id": unit.id,
            "unit_snapshot_label": self._unit_label(unit),
            "responsible_user_id": payload.get("responsible_user_id"),
            "inspected_at": payload.get("inspected_at"),
            "observations": payload.get("observations"),
            "created_by_id": current_user.id,
            "updated_by_id": current_user.id,
        }
        # Drop unset optional keys (except observations, which is fine as an explicit
        # NULL) so the constructor never touches them - e.g. inspected_at stays
        # untouched when not provided, letting its server_default=func.now() apply
        # instead of inserting an explicit NULL that would violate the NOT NULL column.
        data = {key: value for key, value in data.items() if value is not None or key == "observations"}

        inspection = self.repository.create(data)
        if resolved_items:
            self.items.bulk_replace(inspection.id, resolved_items)
        self.audit.log(
            "create",
            "inspection",
            inspection.id,
            current_user,
            {"after": self.audit.snapshot(inspection), "item_count": len(resolved_items)},
            ip_address,
        )
        self.db.commit()
        self.db.refresh(inspection)
        return self.get_inspection(inspection.id, current_user)

    def update_inspection(
        self, inspection_id: int, payload: dict, current_user: User, ip_address: str | None = None
    ) -> Inspection:
        inspection = self.get_inspection(inspection_id, current_user)
        before = self.audit.snapshot(inspection)

        item_inputs = payload.pop("items", None)
        # payload already reflects only the fields the caller explicitly set
        # (router builds it via InspectionUpdate.model_dump(exclude_unset=True)),
        # so an explicit None here means "clear this field" and must be applied,
        # not silently dropped.
        data = dict(payload)
        data["updated_by_id"] = current_user.id

        updated = self.repository.update(inspection, data)
        if item_inputs is not None:
            resolved_items = self._resolve_items(item_inputs, current_user)
            self.items.bulk_replace(updated.id, resolved_items)

        self.audit.log_change("update", "inspection", updated.id, current_user, before, updated, ip_address)
        self.db.commit()
        self.db.refresh(updated)
        return self.get_inspection(updated.id, current_user)

    def set_status(
        self, inspection_id: int, new_status: str, current_user: User, ip_address: str | None = None
    ) -> Inspection:
        inspection = self.get_inspection(inspection_id, current_user)
        allowed = ALLOWED_STATUS_TRANSITIONS.get(inspection.status, frozenset())
        if new_status not in allowed:
            raise AppError(
                409,
                f"Transicao de status invalida: {inspection.status} -> {new_status}.",
                "invalid_status_transition",
            )
        previous_status = inspection.status
        updated = self.repository.update(inspection, {"status": new_status, "updated_by_id": current_user.id})
        self.audit.log(
            "change_status",
            "inspection",
            updated.id,
            current_user,
            {"from": previous_status, "to": new_status},
            ip_address,
        )
        self.db.commit()
        self.db.refresh(updated)
        return updated

    def _resolve_items(self, item_inputs: list[dict], current_user: User) -> list[dict]:
        resolved = []
        for item_input in item_inputs:
            rule = self.rules.get(item_input["irregularity_rule_id"])
            if rule is None:
                raise AppError(404, "Regra de irregularidade nao encontrada.", "irregularity_rule_not_found")
            if (
                current_user.organization_id is not None
                and rule.organization_id is not None
                and rule.organization_id != current_user.organization_id
            ):
                raise AppError(403, "Nao e permitido usar regra de outra organizacao.", "forbidden_scope")
            resolved.append(
                {
                    "irregularity_rule_id": rule.id,
                    "rule_title_snapshot": rule.title,
                    "rule_category_snapshot": rule.category,
                    "rule_base_normativa_snapshot": rule.base_normativa,
                    "note": item_input.get("note"),
                }
            )
        return resolved

    @staticmethod
    def _unit_label(unit: Unit) -> str:
        condominium_name = unit.condominium.name if unit.condominium else ""
        label = f"{condominium_name} - Quadra {unit.block_letter} - Lote {unit.lot_number}"
        if unit.street_name:
            label += f" - {unit.street_name}"
            if unit.house_number:
                label += f", {unit.house_number}"
        return label

    @staticmethod
    def _ensure_unit_visible(unit: Unit, current_user: User) -> None:
        if (
            current_user.organization_id is not None
            and unit.condominium is not None
            and unit.condominium.organization_id != current_user.organization_id
        ):
            raise AppError(403, "Nao e permitido acessar unidade de outra organizacao.", "forbidden_scope")

    @staticmethod
    def _ensure_visible(inspection: Inspection, current_user: User) -> None:
        if (
            current_user.organization_id is not None
            and inspection.unit is not None
            and inspection.unit.condominium is not None
            and inspection.unit.condominium.organization_id != current_user.organization_id
        ):
            raise AppError(403, "Nao e permitido acessar fiscalizacao de outra organizacao.", "forbidden_scope")
