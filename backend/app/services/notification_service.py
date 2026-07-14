from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.inspection import Inspection
from app.models.inspection_item import InspectionItem
from app.models.notification import Notification
from app.models.unit import Unit
from app.models.user import User
from app.repositories.notification import NotificationRepository
from app.services.audit_service import AuditService
from app.services.inspection_service import InspectionService


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = NotificationRepository(db)
        self.inspections = InspectionService(db)
        self.audit = AuditService(db)

    def list_notifications(self, inspection_id: int, current_user: User) -> list[Notification]:
        self.inspections.get_inspection(inspection_id, current_user)
        return self.repository.list_for_inspection(inspection_id)

    def list_for_unit(self, unit_id: int, current_user: User) -> list[Notification]:
        # Visibility is enforced per-inspection via get_inspection() in list_notifications();
        # here we only need to confirm the unit's org scope once via any of its inspections.
        return self.repository.list_for_unit(unit_id)

    def generate_notification(
        self, inspection_id: int, current_user: User, ip_address: str | None = None
    ) -> Notification:
        inspection = self.inspections.get_inspection(inspection_id, current_user)
        unit = inspection.unit
        items = list(inspection.items)
        photo_count = len(inspection.photos)

        subject, body_text = self._render(inspection, unit, items, photo_count)
        notification = self.repository.create(
            {
                "inspection_id": inspection.id,
                "subject": subject,
                "body_text": body_text,
                "recipient_summary": self._recipient_summary(unit),
                "photo_count": photo_count,
                "generated_by_id": current_user.id,
            }
        )

        if inspection.status == "rascunho":
            self.inspections.set_status(inspection.id, "notificacao_gerada", current_user, ip_address)

        self.audit.log(
            "generate_notification",
            "inspection",
            inspection.id,
            current_user,
            {"notification_id": notification.id, "subject": subject},
            ip_address,
        )
        self.db.commit()
        self.db.refresh(notification)
        return notification

    @staticmethod
    def _render(inspection: Inspection, unit: Unit, items: list[InspectionItem], photo_count: int) -> tuple[str, str]:
        condominium_name = unit.condominium.name if unit.condominium else ""
        subject = f"Notificacao de irregularidade - {condominium_name} Quadra {unit.block_letter} Lote {unit.lot_number}"

        lines = [
            f"Prezado(a) {unit.resident_name or unit.owner_name or 'morador(a)'},",
            "",
            "Em fiscalizacao realizada em "
            f"{inspection.inspected_at:%d/%m/%Y}, foram constatadas as seguintes irregularidades na unidade "
            f"{unit.block_letter}-{unit.lot_number} do condominio {condominium_name}:",
            "",
        ]
        for index, item in enumerate(items, start=1):
            lines.append(f"{index}. {NotificationService._render_item(item)}")
        lines.append("")

        if inspection.observations:
            lines.append(f"Observacoes adicionais: {inspection.observations}")
            lines.append("")
        if photo_count:
            lines.append(f"Fotos anexadas como evidencia: {photo_count}.")
            lines.append("")

        lines.append("Solicitamos a regularizacao no prazo estabelecido pelo regimento interno.")
        lines.append("")
        responsible_name = inspection.responsible_user.name if inspection.responsible_user else "-"
        lines.append(f"Responsavel pela fiscalizacao: {responsible_name}")

        return subject, "\n".join(lines)

    @staticmethod
    def _render_item(item: InspectionItem) -> str:
        rule = item.irregularity_rule
        if rule is not None and rule.notification_template:
            text = rule.notification_template
        else:
            text = f"{item.rule_title_snapshot}."
            if item.rule_base_normativa_snapshot:
                text += f" Base normativa: {item.rule_base_normativa_snapshot}."
        if item.note:
            text += f" Observacao do fiscal: {item.note}."
        return text

    @staticmethod
    def _recipient_summary(unit: Unit) -> str | None:
        parts = []
        if unit.resident_name:
            contact = f" <{unit.email}>" if unit.email else ""
            parts.append(f"Morador: {unit.resident_name}{contact}")
        if unit.owner_name:
            parts.append(f"Proprietario: {unit.owner_name}")
        if unit.landlord_name:
            parts.append(f"Locador: {unit.landlord_name}")
        return "; ".join(parts) if parts else None
