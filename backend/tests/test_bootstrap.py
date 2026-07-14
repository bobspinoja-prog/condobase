from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.database import Base
from app.schemas.auth import FirstAdminCreate
from app.services.auth_service import AuthService
from app.utils.errors import AppError


def _session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return Session(engine)


def test_first_admin_bootstrap_creates_organization_and_locks() -> None:
    db = _session()
    service = AuthService(db)

    assert service.bootstrap_status() == {"admin_exists": False, "can_create_first_admin": True}

    admin = service.create_first_admin(
        FirstAdminCreate(
            name="Administrador",
            email="admin@condobase.local",
            password="admin123",
            organization_name="CondoBase Interno",
        )
    )

    assert admin.role == "admin"
    assert admin.organization_id is not None
    assert service.bootstrap_status() == {"admin_exists": True, "can_create_first_admin": False}

    try:
        service.create_first_admin(
            FirstAdminCreate(
                name="Outro Admin",
                email="outro@condobase.local",
                password="admin123",
                organization_name="CondoBase Interno",
            )
        )
    except AppError as exc:
        assert exc.code == "bootstrap_locked"
    else:
        raise AssertionError("bootstrap endpoint should lock after first admin")


def test_refresh_token_is_rotated_and_logout_revokes_session() -> None:
    db = _session()
    service = AuthService(db)
    admin = service.create_first_admin(
        FirstAdminCreate(
            name="Administrador",
            email="admin@condobase.local",
            password="admin123",
            organization_name="CondoBase Interno",
        )
    )

    tokens = service.login("admin@condobase.local", "admin123")
    rotated = service.refresh(tokens["refresh_token"])

    try:
        service.refresh(tokens["refresh_token"])
    except AppError as exc:
        assert exc.code == "refresh_token_revoked"
    else:
        raise AssertionError("old refresh token should be revoked after rotation")

    service.logout(admin, rotated["refresh_token"])
    try:
        service.refresh(rotated["refresh_token"])
    except AppError as exc:
        assert exc.code == "refresh_token_revoked"
    else:
        raise AssertionError("logout should revoke the active refresh token")
