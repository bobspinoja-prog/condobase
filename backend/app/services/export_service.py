from __future__ import annotations

import csv
from io import BytesIO, StringIO

from openpyxl import Workbook
from sqlalchemy.orm import Session

from app.models.inspection import Inspection
from app.models.unit import Unit
from app.models.user import User
from app.repositories.inspection import InspectionRepository
from app.repositories.unit import UnitRepository


EXPORT_HEADERS = [
    "Condominio",
    "Quadra",
    "Lote",
    "Rua",
    "Numero",
    "Morador",
    "Proprietario",
    "Locador",
    "Telefone",
    "Email",
    "Status",
    "Observacoes",
]


class UnitExportService:
    def __init__(self, db: Session) -> None:
        self.units = UnitRepository(db)

    def csv_bytes(self, current_user: User) -> bytes:
        output = StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(EXPORT_HEADERS)
        for unit in self._units(current_user):
            writer.writerow(self._row(unit))
        return output.getvalue().encode("utf-8-sig")

    def xlsx_bytes(self, current_user: User) -> bytes:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Unidades"
        sheet.append(EXPORT_HEADERS)
        for unit in self._units(current_user):
            sheet.append(self._row(unit))

        output = BytesIO()
        workbook.save(output)
        return output.getvalue()

    def _units(self, current_user: User) -> list[Unit]:
        return self.units.list(limit=10000, organization_id=current_user.organization_id)

    @staticmethod
    def _row(unit: Unit) -> list[str]:
        return [
            unit.condominium_name or "",
            unit.block_letter or "",
            unit.lot_number or "",
            unit.street_name or "",
            unit.house_number or "",
            unit.resident_name or "",
            unit.owner_name or "",
            unit.landlord_name or "",
            unit.phone or "",
            unit.email or "",
            unit.status or "",
            unit.notes or "",
        ]


INSPECTION_EXPORT_HEADERS = [
    "Condominio",
    "Quadra",
    "Lote",
    "Rua",
    "Numero",
    "Status",
    "Irregularidades",
    "Responsavel",
    "Data",
    "Notificacao gerada",
]


class InspectionExportService:
    def __init__(self, db: Session) -> None:
        self.inspections = InspectionRepository(db)

    def csv_bytes(self, current_user: User) -> bytes:
        output = StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(INSPECTION_EXPORT_HEADERS)
        for inspection in self._inspections(current_user):
            writer.writerow(self._row(inspection))
        return output.getvalue().encode("utf-8-sig")

    def xlsx_bytes(self, current_user: User) -> bytes:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Fiscalizacoes"
        sheet.append(INSPECTION_EXPORT_HEADERS)
        for inspection in self._inspections(current_user):
            sheet.append(self._row(inspection))

        output = BytesIO()
        workbook.save(output)
        return output.getvalue()

    def _inspections(self, current_user: User) -> list[Inspection]:
        return self.inspections.list(limit=10000, organization_id=current_user.organization_id)

    @staticmethod
    def _row(inspection: Inspection) -> list[str]:
        unit = inspection.unit
        irregularities = "; ".join(item.rule_title_snapshot for item in inspection.items)
        return [
            (unit.condominium_name or "") if unit else "",
            (unit.block_letter or "") if unit else "",
            (unit.lot_number or "") if unit else "",
            (unit.street_name or "") if unit else "",
            (unit.house_number or "") if unit else "",
            inspection.status,
            irregularities,
            inspection.responsible_user.name if inspection.responsible_user else "",
            inspection.inspected_at.strftime("%d/%m/%Y") if inspection.inspected_at else "",
            "Sim" if inspection.notifications else "Nao",
        ]
