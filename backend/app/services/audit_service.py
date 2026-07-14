from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.audit_log import AuditLogRepository


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = AuditLogRepository(db)

    def log(
        self,
        action: str,
        entity_type: str,
        entity_id: int | str | None,
        user: User | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
        result: str = "success",
    ) -> None:
        audit_details = dict(details or {})
        audit_details.setdefault("result", result)
        self.repository.create(
            {
                "user_id": user.id if user else None,
                "action": action,
                "entity_type": entity_type,
                "entity_id": str(entity_id) if entity_id is not None else None,
                "details": audit_details,
                "ip_address": ip_address,
            }
        )

    def log_change(
        self,
        action: str,
        entity_type: str,
        entity_id: int | str | None,
        user: User | None,
        before: dict[str, Any] | None,
        after_model: Any,
        ip_address: str | None = None,
    ) -> None:
        after = self.snapshot(after_model)
        self.log(
            action,
            entity_type,
            entity_id,
            user,
            {
                "before": before,
                "after": after,
                "changed_fields": self.changed_fields(before or {}, after),
            },
            ip_address,
        )

    @staticmethod
    def snapshot(model: Any, exclude: set[str] | None = None) -> dict[str, Any]:
        exclude = exclude or set()
        result: dict[str, Any] = {}
        for column in model.__table__.columns:
            key = column.name
            if key in exclude:
                continue
            value = getattr(model, key)
            if isinstance(value, (datetime, date)):
                value = value.isoformat()
            result[key] = value
        return result

    @staticmethod
    def changed_fields(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
        keys = set(before) | set(after)
        return sorted(key for key in keys if before.get(key) != after.get(key))
