from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.export_service import InspectionExportService, UnitExportService
from app.utils.dependencies import client_ip, require_permissions

router = APIRouter(prefix="/exports", tags=["Exports"])


@router.get("/units.csv")
def export_units_csv(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("exports.units")),
) -> Response:
    content = UnitExportService(db).csv_bytes(current_user)
    AuditService(db).log(
        "export_units",
        "unit",
        None,
        current_user,
        {"format": "csv", "size_bytes": len(content)},
        client_ip(request),
    )
    db.commit()
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="condobase_units.csv"'},
    )


@router.get("/units.xlsx")
def export_units_xlsx(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("exports.units")),
) -> Response:
    content = UnitExportService(db).xlsx_bytes(current_user)
    AuditService(db).log(
        "export_units",
        "unit",
        None,
        current_user,
        {"format": "xlsx", "size_bytes": len(content)},
        client_ip(request),
    )
    db.commit()
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="condobase_units.xlsx"'},
    )


@router.get("/inspections.csv")
def export_inspections_csv(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("exports.inspections")),
) -> Response:
    content = InspectionExportService(db).csv_bytes(current_user)
    AuditService(db).log(
        "export_inspections",
        "inspection",
        None,
        current_user,
        {"format": "csv", "size_bytes": len(content)},
        client_ip(request),
    )
    db.commit()
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="condobase_fiscalizacoes.csv"'},
    )


@router.get("/inspections.xlsx")
def export_inspections_xlsx(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("exports.inspections")),
) -> Response:
    content = InspectionExportService(db).xlsx_bytes(current_user)
    AuditService(db).log(
        "export_inspections",
        "inspection",
        None,
        current_user,
        {"format": "xlsx", "size_bytes": len(content)},
        client_ip(request),
    )
    db.commit()
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="condobase_fiscalizacoes.xlsx"'},
    )
