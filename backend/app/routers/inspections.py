from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.inspection import Inspection
from app.models.user import User
from app.schemas.inspection import (
    AiSuggestionItem,
    InspectionCreate,
    InspectionItemRead,
    InspectionPhotoRead,
    InspectionRead,
    InspectionStatusUpdate,
    InspectionUpdate,
    NotificationRead,
)
from app.services.ai_suggestion_service import AiSuggestionService
from app.services.inspection_photo_service import InspectionPhotoService
from app.services.inspection_service import InspectionService
from app.services.notification_service import NotificationService
from app.utils.dependencies import client_ip, require_permissions
from app.utils.errors import AppError

router = APIRouter(prefix="/inspections", tags=["Inspections"])

MAX_PHOTO_UPLOAD_BYTES = 16 * 1024 * 1024


def _to_read(inspection: Inspection) -> InspectionRead:
    return InspectionRead(
        id=inspection.id,
        public_id=inspection.public_id,
        unit_id=inspection.unit_id,
        unit_snapshot_label=inspection.unit_snapshot_label,
        responsible_user_id=inspection.responsible_user_id,
        status=inspection.status,
        inspected_at=inspection.inspected_at,
        observations=inspection.observations,
        items=[InspectionItemRead.model_validate(item) for item in inspection.items],
        photo_count=len(inspection.photos),
        created_at=inspection.created_at,
        updated_at=inspection.updated_at,
    )


@router.get("", response_model=list[InspectionRead])
def list_inspections(
    unit_id: int | None = None,
    status_filter: str | None = None,
    condominium_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.view")),
) -> list[InspectionRead]:
    inspections = InspectionService(db).list_inspections(
        current_user,
        unit_id=unit_id,
        status=status_filter,
        condominium_id=condominium_id,
        skip=skip,
        limit=limit,
    )
    return [_to_read(inspection) for inspection in inspections]


@router.get("/notifications", response_model=list[NotificationRead])
def list_notifications_for_unit(
    unit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.view")),
) -> list[NotificationRead]:
    notifications = NotificationService(db).list_for_unit(unit_id, current_user)
    return [NotificationRead.model_validate(item) for item in notifications]


@router.get("/{inspection_id}", response_model=InspectionRead)
def get_inspection(
    inspection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.view")),
) -> InspectionRead:
    return _to_read(InspectionService(db).get_inspection(inspection_id, current_user))


@router.post("", response_model=InspectionRead, status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: InspectionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.create")),
) -> InspectionRead:
    data = payload.model_dump()
    inspection = InspectionService(db).create_inspection(data, current_user, client_ip(request))
    return _to_read(inspection)


@router.put("/{inspection_id}", response_model=InspectionRead)
def update_inspection(
    inspection_id: int,
    payload: InspectionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.edit")),
) -> InspectionRead:
    data = payload.model_dump(exclude_unset=True)
    inspection = InspectionService(db).update_inspection(inspection_id, data, current_user, client_ip(request))
    return _to_read(inspection)


@router.post("/{inspection_id}/status", response_model=InspectionRead)
def update_inspection_status(
    inspection_id: int,
    payload: InspectionStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.edit")),
) -> InspectionRead:
    service = InspectionService(db)
    inspection = service.set_status(inspection_id, payload.status, current_user, client_ip(request))
    return _to_read(service.get_inspection(inspection.id, current_user))


@router.get("/{inspection_id}/photos", response_model=list[InspectionPhotoRead])
def list_inspection_photos(
    inspection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.view")),
) -> list[InspectionPhotoRead]:
    photos = InspectionPhotoService(db).list_photos(inspection_id, current_user)
    return [InspectionPhotoRead.model_validate(photo) for photo in photos]


@router.post("/{inspection_id}/photos", response_model=InspectionPhotoRead, status_code=status.HTTP_201_CREATED)
async def upload_inspection_photo(
    inspection_id: int,
    request: Request,
    original_filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.manage_photos")),
) -> InspectionPhotoRead:
    content = await request.body()
    if not content:
        raise AppError(400, "Envie a foto no corpo da requisicao.", "empty_upload")
    if len(content) > MAX_PHOTO_UPLOAD_BYTES:
        raise AppError(413, "Foto acima do limite permitido.", "upload_too_large")
    content_type = request.headers.get("content-type", "application/octet-stream")
    photo = InspectionPhotoService(db).add_photo(
        inspection_id, content, original_filename, content_type, current_user, client_ip(request)
    )
    return InspectionPhotoRead.model_validate(photo)


@router.get("/{inspection_id}/photos/{photo_id}")
def download_inspection_photo(
    inspection_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.view")),
) -> FileResponse:
    path, photo = InspectionPhotoService(db).file_path(inspection_id, photo_id, current_user)
    return FileResponse(path, media_type=photo.content_type, filename=photo.original_filename)


@router.delete("/{inspection_id}/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inspection_photo(
    inspection_id: int,
    photo_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.manage_photos")),
) -> Response:
    InspectionPhotoService(db).remove_photo(inspection_id, photo_id, current_user, client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{inspection_id}/notifications", response_model=NotificationRead, status_code=status.HTTP_201_CREATED)
def generate_inspection_notification(
    inspection_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.generate_notification")),
) -> NotificationRead:
    notification = NotificationService(db).generate_notification(inspection_id, current_user, client_ip(request))
    return NotificationRead.model_validate(notification)


@router.get("/{inspection_id}/notifications", response_model=list[NotificationRead])
def list_inspection_notifications(
    inspection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.view")),
) -> list[NotificationRead]:
    notifications = NotificationService(db).list_notifications(inspection_id, current_user)
    return [NotificationRead.model_validate(item) for item in notifications]


@router.post("/{inspection_id}/ai-suggest", response_model=list[AiSuggestionItem])
def suggest_inspection_irregularities(
    inspection_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.manage_photos")),
) -> list[AiSuggestionItem]:
    suggestions = AiSuggestionService(db).suggest(inspection_id, current_user, client_ip(request))
    return [AiSuggestionItem.model_validate(item) for item in suggestions]
