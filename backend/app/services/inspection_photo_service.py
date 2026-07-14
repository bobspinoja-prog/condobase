from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.inspection_photo import InspectionPhoto
from app.models.user import User
from app.repositories.inspection_photo import InspectionPhotoRepository
from app.services.audit_service import AuditService
from app.services.inspection_service import InspectionService
from app.utils.checksum import sha256_bytes
from app.utils.errors import AppError

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
}


class InspectionPhotoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = InspectionPhotoRepository(db)
        self.inspections = InspectionService(db)
        self.audit = AuditService(db)
        self.media_dir = Path(settings.inspection_media_dir)

    def list_photos(self, inspection_id: int, current_user: User) -> list[InspectionPhoto]:
        self.inspections.get_inspection(inspection_id, current_user)
        return self.repository.list_for_inspection(inspection_id)

    def add_photo(
        self,
        inspection_id: int,
        content: bytes,
        original_filename: str,
        content_type: str,
        current_user: User,
        ip_address: str | None = None,
    ) -> InspectionPhoto:
        self.inspections.get_inspection(inspection_id, current_user)

        extension = ALLOWED_CONTENT_TYPES.get(content_type.casefold())
        if extension is None:
            raise AppError(400, "Formato de foto nao suportado. Use JPEG ou PNG.", "invalid_photo_type")
        if len(content) > settings.max_inspection_photo_bytes:
            raise AppError(413, "Foto acima do limite permitido.", "photo_too_large")

        filename = f"{uuid4().hex}{extension}"
        directory = self.media_dir / str(inspection_id)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / filename).write_bytes(content)

        photo = self.repository.create(
            {
                "inspection_id": inspection_id,
                "filename": filename,
                "original_filename": original_filename,
                "content_type": content_type,
                "size_bytes": len(content),
                "checksum_sha256": sha256_bytes(content),
                "storage_path": f"{inspection_id}/{filename}",
                "uploaded_by_id": current_user.id,
            }
        )
        self.audit.log(
            "add_photo",
            "inspection",
            inspection_id,
            current_user,
            {"photo_id": photo.id, "size_bytes": photo.size_bytes, "checksum_sha256": photo.checksum_sha256},
            ip_address,
        )
        self.db.commit()
        self.db.refresh(photo)
        return photo

    def remove_photo(
        self, inspection_id: int, photo_id: int, current_user: User, ip_address: str | None = None
    ) -> None:
        self.inspections.get_inspection(inspection_id, current_user)
        photo = self._get_owned_photo(inspection_id, photo_id)

        path = self._safe_path(photo)
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass

        self.repository.delete(photo)
        self.audit.log("remove_photo", "inspection", inspection_id, current_user, {"photo_id": photo_id}, ip_address)
        self.db.commit()

    def file_path(self, inspection_id: int, photo_id: int, current_user: User) -> tuple[Path, InspectionPhoto]:
        self.inspections.get_inspection(inspection_id, current_user)
        photo = self._get_owned_photo(inspection_id, photo_id)
        path = self._safe_path(photo)
        if not path.exists():
            raise AppError(404, "Foto nao encontrada.", "photo_not_found")
        return path, photo

    def _get_owned_photo(self, inspection_id: int, photo_id: int) -> InspectionPhoto:
        photo = self.repository.get(photo_id)
        if photo is None or photo.inspection_id != inspection_id:
            raise AppError(404, "Foto nao encontrada.", "photo_not_found")
        return photo

    def _safe_path(self, photo: InspectionPhoto) -> Path:
        root = self.media_dir.resolve()
        path = (self.media_dir / photo.storage_path).resolve()
        if root not in path.parents:
            raise AppError(400, "Caminho de foto invalido.", "invalid_photo_path")
        return path
