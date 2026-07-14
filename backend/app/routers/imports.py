from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.transfer import ImportPreviewReport, ImportReport
from app.services.import_service import UnitImportService
from app.utils.dependencies import client_ip, require_permissions
from app.utils.errors import AppError

router = APIRouter(prefix="/imports", tags=["Imports"])


@router.post("/units/excel", response_model=ImportReport)
async def import_units_excel(
    request: Request,
    condominium_id: int | None = None,
    update_existing: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("imports.units")),
) -> ImportReport:
    content = await request.body()
    if not content:
        raise AppError(400, "Envie o arquivo Excel no corpo da requisicao.", "empty_upload")
    if len(content) > settings.max_import_bytes:
        raise AppError(413, "Arquivo acima do limite permitido.", "upload_too_large")
    return UnitImportService(db).import_excel(content, current_user, condominium_id, update_existing, client_ip(request))


@router.post("/units/excel/preview", response_model=ImportPreviewReport)
async def preview_units_excel(
    request: Request,
    condominium_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("imports.units")),
) -> ImportPreviewReport:
    content = await request.body()
    if not content:
        raise AppError(400, "Envie o arquivo Excel no corpo da requisicao.", "empty_upload")
    if len(content) > settings.max_import_bytes:
        raise AppError(413, "Arquivo acima do limite permitido.", "upload_too_large")
    return UnitImportService(db).preview_excel(content, current_user, condominium_id)
