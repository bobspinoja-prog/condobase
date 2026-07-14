from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.irregularity_rule import IrregularityRule
from app.models.user import User
from app.repositories.irregularity_rule import IrregularityRuleRepository
from app.services.audit_service import AuditService
from app.utils.errors import AppError


class IrregularityRuleService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = IrregularityRuleRepository(db)
        self.audit = AuditService(db)

    def list_rules(
        self,
        current_user: User,
        active_only: bool = True,
        category: str | None = None,
    ) -> list[IrregularityRule]:
        return self.repository.list(
            active_only=active_only,
            category=category,
            organization_id=current_user.organization_id,
        )

    def get_rule(self, rule_id: int, current_user: User) -> IrregularityRule:
        rule = self.repository.get(rule_id)
        if rule is None:
            raise AppError(404, "Regra de irregularidade nao encontrada.", "irregularity_rule_not_found")
        self._ensure_visible(rule, current_user)
        return rule

    def create_rule(self, payload: dict, current_user: User, ip_address: str | None = None) -> IrregularityRule:
        data = self._normalize(payload)
        data["organization_id"] = current_user.organization_id
        data["created_by_id"] = current_user.id
        data["updated_by_id"] = current_user.id
        rule = self.repository.create(data)
        self.audit.log(
            "create", "irregularity_rule", rule.id, current_user, {"after": self.audit.snapshot(rule)}, ip_address
        )
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def update_rule(
        self, rule_id: int, payload: dict, current_user: User, ip_address: str | None = None
    ) -> IrregularityRule:
        rule = self.get_rule(rule_id, current_user)
        before = self.audit.snapshot(rule)
        data = self._normalize(payload)
        data["updated_by_id"] = current_user.id
        updated = self.repository.update(rule, data)
        self.audit.log_change("update", "irregularity_rule", updated.id, current_user, before, updated, ip_address)
        self.db.commit()
        self.db.refresh(updated)
        return updated

    def deactivate_rule(self, rule_id: int, current_user: User, ip_address: str | None = None) -> IrregularityRule:
        rule = self.get_rule(rule_id, current_user)
        before = self.audit.snapshot(rule)
        deactivated = self.repository.deactivate(rule)
        self.audit.log_change(
            "deactivate", "irregularity_rule", deactivated.id, current_user, before, deactivated, ip_address
        )
        self.db.commit()
        self.db.refresh(deactivated)
        return deactivated

    @staticmethod
    def _normalize(data: dict) -> dict:
        normalized: dict = {}
        for key, value in data.items():
            if isinstance(value, str):
                value = value.strip()
                if value == "":
                    value = None
            normalized[key] = value
        return normalized

    @staticmethod
    def _ensure_visible(rule: IrregularityRule, current_user: User) -> None:
        if (
            current_user.organization_id is not None
            and rule.organization_id is not None
            and rule.organization_id != current_user.organization_id
        ):
            raise AppError(403, "Nao e permitido acessar regra de outra organizacao.", "forbidden_scope")
