from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.condominium import Condominium
from app.models.unit import UNIT_STATUS_VALUES, Unit
from app.models.user import User


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def summary(self, current_user: User) -> dict[str, int]:
        statement = (
            select(Unit.status, func.count(Unit.id))
            .join(Unit.condominium)
            .where(Unit.deleted_at.is_(None))
            .group_by(Unit.status)
        )
        if current_user.organization_id is not None:
            statement = statement.where(Condominium.organization_id == current_user.organization_id)
        rows = self.db.execute(statement).all()
        counts = {status: 0 for status in UNIT_STATUS_VALUES}
        for status, total in rows:
            counts[status] = int(total)
        counts["total"] = sum(counts.values())
        return {
            "total_unidades": counts["total"],
            "ativas": counts["ativo"],
            "inativas": counts["inativo"],
            "alugadas": counts["alugado"],
            "vazias": counts["vazio"],
            "reservadas": counts["reservado"],
            "em_obra": counts["em_obra"],
            "em_revisao": counts["em_revisao"],
        }
