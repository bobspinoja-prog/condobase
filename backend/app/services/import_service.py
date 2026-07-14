from __future__ import annotations

from io import BytesIO
from typing import Any
from unicodedata import normalize as unicode_normalize

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.condominium import CondominiumRepository
from app.repositories.unit import UnitRepository
from app.schemas.transfer import ImportErrorItem, ImportPreviewItem, ImportPreviewReport, ImportReport
from app.schemas.unit import UnitCreate, UnitUpdate
from app.services.audit_service import AuditService
from app.services.unit_service import UnitService
from app.utils.errors import AppError


HEADER_ALIASES = {
    "condominio": "condominium",
    "condominium": "condominium",
    "quadra": "block_letter",
    "bloco": "block_letter",
    "block": "block_letter",
    "block_letter": "block_letter",
    "lote": "lot_number",
    "lot": "lot_number",
    "lot_number": "lot_number",
    "rua": "street_name",
    "street": "street_name",
    "street_name": "street_name",
    "numero": "house_number",
    "n": "house_number",
    "house_number": "house_number",
    "morador": "resident_name",
    "resident": "resident_name",
    "resident_name": "resident_name",
    "proprietario": "owner_name",
    "owner": "owner_name",
    "owner_name": "owner_name",
    "locador": "landlord_name",
    "landlord": "landlord_name",
    "landlord_name": "landlord_name",
    "telefone": "phone",
    "phone": "phone",
    "email": "email",
    "e-mail": "email",
    "observacoes": "notes",
    "observacao": "notes",
    "notes": "notes",
    "status": "status",
}

STATUS_ALIASES = {
    "ativo": "ativo",
    "inativo": "inativo",
    "alugado": "alugado",
    "vazio": "vazio",
    "reservado": "reservado",
    "obra": "em_obra",
    "em obra": "em_obra",
    "em obras": "em_obra",
    "em_obra": "em_obra",
    "em revisao": "em_revisao",
    "em_revisao": "em_revisao",
    "revisao": "em_revisao",
}


class UnitImportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.units = UnitRepository(db)
        self.condominiums = CondominiumRepository(db)
        self.unit_service = UnitService(db)
        self.audit = AuditService(db)

    def import_excel(
        self,
        content: bytes,
        current_user: User,
        condominium_id: int | None = None,
        update_existing: bool = False,
        ip_address: str | None = None,
    ) -> ImportReport:
        try:
            workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
        except Exception as exc:
            raise AppError(400, "Arquivo Excel invalido ou corrompido.", "invalid_excel") from exc

        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            raise AppError(400, "Planilha vazia.", "empty_import")

        headers = [self._map_header(value) for value in rows[0]]
        if "block_letter" not in headers or "lot_number" not in headers:
            raise AppError(400, "A planilha precisa conter Quadra e Lote.", "missing_required_columns")

        report = ImportReport(total_rows=0, created=0, updated=0, skipped=0, errors=[])

        for row_index, row in enumerate(rows[1:], start=2):
            if self._row_is_empty(row):
                continue
            report.total_rows += 1
            try:
                data = self._row_data(headers, row)
                resolved_condominium_id = self._resolve_condominium_id(data.pop("condominium", None), condominium_id, current_user)
                data["condominium_id"] = resolved_condominium_id
                if data.get("status"):
                    data["status"] = self._normalize_status(str(data["status"]))

                duplicate = self.units.find_duplicate(
                    resolved_condominium_id,
                    str(data["block_letter"]).strip(),
                    str(data["lot_number"]).strip(),
                )
                if duplicate and update_existing:
                    updated_payload = UnitUpdate(**data)
                    self.unit_service.update_unit(duplicate.id, updated_payload, current_user, ip_address)
                    report.updated += 1
                elif duplicate:
                    report.skipped += 1
                    report.errors.append(ImportErrorItem(row=row_index, message="Unidade duplicada; linha ignorada."))
                else:
                    create_payload = UnitCreate(**data)
                    self.unit_service.create_unit(create_payload, current_user, ip_address)
                    report.created += 1
            except AppError as exc:
                report.skipped += 1
                report.errors.append(ImportErrorItem(row=row_index, message=exc.message))
            except Exception as exc:
                report.skipped += 1
                report.errors.append(ImportErrorItem(row=row_index, message=str(exc)))

        self.audit.log(
            "import_units",
            "unit",
            None,
            current_user,
            {
                "total_rows": report.total_rows,
                "created": report.created,
                "updated": report.updated,
                "skipped": report.skipped,
                "errors": [error.model_dump() for error in report.errors[:25]],
            },
            ip_address,
        )
        self.db.commit()
        return report

    def preview_excel(
        self,
        content: bytes,
        current_user: User,
        condominium_id: int | None = None,
        max_rows: int = 100,
    ) -> ImportPreviewReport:
        try:
            workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
        except Exception as exc:
            raise AppError(400, "Arquivo Excel invalido ou corrompido.", "invalid_excel") from exc

        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            raise AppError(400, "Planilha vazia.", "empty_import")

        headers = [self._map_header(value) for value in rows[0]]
        if "block_letter" not in headers or "lot_number" not in headers:
            raise AppError(400, "A planilha precisa conter Quadra e Lote.", "missing_required_columns")

        preview_rows: list[ImportPreviewItem] = []
        total_rows = 0
        valid_rows = 0
        duplicate_rows = 0
        error_rows = 0

        for row_index, row in enumerate(rows[1:], start=2):
            if self._row_is_empty(row):
                continue
            total_rows += 1
            try:
                data = self._row_data(headers, row)
                resolved_condominium_id = self._resolve_condominium_id(data.pop("condominium", None), condominium_id, current_user)
                data["condominium_id"] = resolved_condominium_id
                if data.get("status"):
                    data["status"] = self._normalize_status(str(data["status"]))
                UnitCreate(**data)
                duplicate = self.units.find_duplicate(
                    resolved_condominium_id,
                    str(data["block_letter"]).strip(),
                    str(data["lot_number"]).strip(),
                )
                if duplicate:
                    duplicate_rows += 1
                    status = "duplicate"
                    message = "Unidade existente; sera atualizada somente se update_existing=true."
                else:
                    valid_rows += 1
                    status = "valid"
                    message = None
            except AppError as exc:
                error_rows += 1
                status = "error"
                message = exc.message
                data = {"raw": [str(value) if value is not None else "" for value in row]}
            except Exception as exc:
                error_rows += 1
                status = "error"
                message = str(exc)
                data = {"raw": [str(value) if value is not None else "" for value in row]}

            if len(preview_rows) < max_rows:
                preview_rows.append(ImportPreviewItem(row=row_index, status=status, message=message, data=data))

        return ImportPreviewReport(
            total_rows=total_rows,
            valid_rows=valid_rows,
            duplicate_rows=duplicate_rows,
            error_rows=error_rows,
            rows=preview_rows,
        )

    def _resolve_condominium_id(self, condominium_name: Any, fallback_id: int | None, current_user: User) -> int:
        if condominium_name:
            condominium = self.condominiums.get_by_name(str(condominium_name).strip(), current_user.organization_id)
            if condominium is None:
                raise AppError(404, f"Condominio nao encontrado: {condominium_name}", "condominium_not_found")
            return condominium.id
        if fallback_id is None:
            raise AppError(400, "Informe condominium_id ou uma coluna Condominio.", "missing_condominium")
        condominium = self.condominiums.get(fallback_id)
        if condominium is None:
            raise AppError(404, "Condominio nao encontrado.", "condominium_not_found")
        return condominium.id

    @staticmethod
    def _row_data(headers: list[str | None], row: tuple[Any, ...]) -> dict[str, Any]:
        data: dict[str, Any] = {}
        for header, value in zip(headers, row, strict=False):
            if header is None:
                continue
            if isinstance(value, str):
                value = value.strip()
            if value not in (None, ""):
                data[header] = str(value) if header in {"block_letter", "lot_number", "house_number", "phone"} else value
        return data

    @staticmethod
    def _map_header(value: Any) -> str | None:
        if value is None:
            return None
        normalized = UnitImportService._normalize_key(str(value))
        return HEADER_ALIASES.get(normalized)

    @staticmethod
    def _normalize_status(value: str) -> str:
        normalized = UnitImportService._normalize_key(value)
        status = STATUS_ALIASES.get(normalized)
        if status is None:
            raise AppError(400, f"Status invalido: {value}", "invalid_status")
        return status

    @staticmethod
    def _normalize_key(value: str) -> str:
        ascii_value = unicode_normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
        return " ".join(ascii_value.strip().casefold().replace("_", " ").replace("-", " ").split())

    @staticmethod
    def _row_is_empty(row: tuple[Any, ...]) -> bool:
        return all(value in (None, "") for value in row)
