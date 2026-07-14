from io import BytesIO

from openpyxl import Workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.config import settings
from app.core.database import Base
from app.models.audit_log import AuditLog
from app.schemas.auth import FirstAdminCreate
from app.schemas.condominium import CondominiumCreate
from app.services.auth_service import AuthService
from app.services.backup_service import BackupService
from app.services.condominium_service import CondominiumService
from app.services.import_service import UnitImportService
from app.utils.errors import AppError


def _session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return Session(engine)


def _admin(db: Session):
    return AuthService(db).create_first_admin(
        FirstAdminCreate(
            name="Administrador",
            email="admin@condobase.local",
            password="admin123",
            organization_name="CondoBase Interno",
        )
    )


def _workbook_bytes() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Condominio", "Quadra", "Lote", "Status"])
    sheet.append(["Residencial Alpha", "A", "101", "em obra"])
    sheet.append(["Residencial Alpha", "B", "202", "ativo"])
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def test_import_preview_validates_without_persisting_rows() -> None:
    db = _session()
    admin = _admin(db)
    CondominiumService(db).create_condominium(
        CondominiumCreate(name="Residencial Alpha"),
        admin,
    )

    report = UnitImportService(db).preview_excel(_workbook_bytes(), admin)

    assert report.total_rows == 2
    assert report.valid_rows == 2
    assert report.error_rows == 0
    assert report.rows[0].data["status"] == "em_obra"


def test_backup_response_includes_integrity_checksum(tmp_path, monkeypatch) -> None:
    db = _session()
    admin = _admin(db)
    monkeypatch.setattr(settings, "backup_dir", str(tmp_path))

    response = BackupService(db).create_backup(admin)
    integrity = BackupService(db).verify_backup(response.filename)

    assert len(response.checksum_sha256) == 64
    assert integrity.valid is True
    assert integrity.checksum_sha256 == response.checksum_sha256


def test_failed_login_is_audited() -> None:
    db = _session()
    _admin(db)

    try:
        AuthService(db).login("admin@condobase.local", "senha-errada", ip_address="127.0.0.1")
    except AppError as exc:
        assert exc.code == "invalid_credentials"
    else:
        raise AssertionError("login should fail")

    audit = db.query(AuditLog).filter(AuditLog.action == "login_failed").one()
    assert audit.ip_address == "127.0.0.1"
    assert audit.details["result"] == "failure"
