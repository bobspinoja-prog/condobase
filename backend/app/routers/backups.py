from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.transfer import BackupIntegrityResponse, BackupResponse
from app.services.backup_service import BackupService
from app.utils.dependencies import client_ip, require_permissions

router = APIRouter(prefix="/backups", tags=["Backups"])


@router.post("", response_model=BackupResponse, status_code=status.HTTP_201_CREATED)
def create_backup(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("backup.manage")),
) -> BackupResponse:
    return BackupService(db).create_backup(current_user, client_ip(request))


@router.get("/{filename}")
def download_backup(
    filename: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("backup.manage")),
) -> FileResponse:
    service = BackupService(db)
    path = service.file_path(filename)
    service.record_download(filename, current_user, client_ip(request))
    return FileResponse(path, media_type="application/json", filename=path.name)


@router.get("/{filename}/verify", response_model=BackupIntegrityResponse)
def verify_backup(
    filename: str,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_permissions("backup.manage")),
) -> BackupIntegrityResponse:
    return BackupService(db).verify_backup(filename)
