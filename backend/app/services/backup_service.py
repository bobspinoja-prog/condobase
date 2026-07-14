from __future__ import annotations

import json
from hashlib import sha256
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit_log import AuditLog
from app.models.condominium import Condominium
from app.models.organization import Organization
from app.models.unit import Unit
from app.models.user import User
from app.schemas.transfer import BackupIntegrityResponse, BackupResponse
from app.services.audit_service import AuditService
from app.utils.errors import AppError


class BackupService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit = AuditService(db)
        self.backup_dir = Path(settings.backup_dir)

    def create_backup(self, current_user: User, ip_address: str | None = None) -> BackupResponse:
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        created_at = datetime.now(UTC)
        filename = f"condobase_backup_{created_at.strftime('%Y%m%d_%H%M%S')}.json"
        path = self.backup_dir / filename

        data = {
            "created_at": created_at.isoformat(),
            "organizations": [self._snapshot(item) for item in self.db.scalars(select(Organization)).all()],
            "condominiums": [self._snapshot(item) for item in self.db.scalars(select(Condominium)).all()],
            "units": [self._snapshot(item) for item in self.db.scalars(select(Unit)).all()],
            "users": [self._snapshot(item, exclude={"hashed_password"}) for item in self.db.scalars(select(User)).all()],
            "audit_logs": [self._snapshot(item) for item in self.db.scalars(select(AuditLog)).all()],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        size = path.stat().st_size
        checksum = self._checksum(path)
        path.with_suffix(".json.sha256").write_text(f"{checksum}  {filename}\n", encoding="utf-8")

        self.audit.log(
            "create_backup",
            "backup",
            filename,
            current_user,
            {"filename": filename, "size_bytes": size, "checksum_sha256": checksum},
            ip_address,
        )
        self.db.commit()

        return BackupResponse(
            filename=filename,
            path=str(path),
            created_at=created_at,
            size_bytes=size,
            checksum_sha256=checksum,
        )

    def verify_backup(self, filename: str) -> BackupIntegrityResponse:
        path = self.file_path(filename)
        checksum = self._checksum(path)
        checksum_path = path.with_suffix(".json.sha256")
        expected = None
        if checksum_path.exists():
            expected = checksum_path.read_text(encoding="utf-8").split()[0]
        return BackupIntegrityResponse(
            filename=path.name,
            checksum_sha256=checksum,
            expected_checksum_sha256=expected,
            valid=expected is not None and checksum == expected,
        )

    def record_download(self, filename: str, current_user: User, ip_address: str | None = None) -> None:
        integrity = self.verify_backup(filename)
        self.audit.log(
            "download_backup",
            "backup",
            filename,
            current_user,
            {
                "filename": filename,
                "checksum_sha256": integrity.checksum_sha256,
                "integrity_valid": integrity.valid,
            },
            ip_address,
        )
        self.db.commit()

    def file_path(self, filename: str) -> Path:
        safe_name = Path(filename).name
        if safe_name != filename or not safe_name.endswith(".json"):
            raise AppError(400, "Nome de backup invalido.", "invalid_backup_name")
        path = (self.backup_dir / safe_name).resolve()
        root = self.backup_dir.resolve()
        if root not in path.parents and path != root:
            raise AppError(400, "Caminho de backup invalido.", "invalid_backup_path")
        if not path.exists():
            raise AppError(404, "Backup nao encontrado.", "backup_not_found")
        return path

    @staticmethod
    def _snapshot(model: Any, exclude: set[str] | None = None) -> dict[str, Any]:
        exclude = exclude or set()
        result: dict[str, Any] = {}
        for column in model.__table__.columns:
            key = column.name
            if key in exclude:
                continue
            value = getattr(model, key)
            if isinstance(value, datetime):
                value = value.isoformat()
            result[key] = value
        return result

    @staticmethod
    def _checksum(path: Path) -> str:
        digest = sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
