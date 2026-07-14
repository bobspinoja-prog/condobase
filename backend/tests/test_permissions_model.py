from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.database import Base
from app.schemas.auth import FirstAdminCreate
from app.schemas.condominium import CondominiumCreate
from app.schemas.unit import UnitCreate, UnitUpdate
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService
from app.services.condominium_service import CondominiumService
from app.services.unit_service import UnitService
from app.services.user_service import UserService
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


def test_user_permission_overrides_control_unit_field_updates() -> None:
    db = _session()
    admin = _admin(db)
    condominium = CondominiumService(db).create_condominium(CondominiumCreate(name="Residencial Alpha"), admin)
    unit = UnitService(db).create_unit(
        UnitCreate(
            condominium_id=condominium.id,
            block_letter="A",
            lot_number="101",
            street_name="Rua Antiga",
            owner_name="Proprietario Original",
        ),
        admin,
    )
    engineer = UserService(db).create_user(
        UserCreate(
            name="Engenharia Endereco",
            email="obra@condobase.local",
            password="admin123",
            role="engenharia",
            permissions=["units.view", "units.search", "units.update_address"],
        ),
        admin,
    )

    assert "units.update_address" in engineer.permissions
    assert "units.edit" not in engineer.permissions

    updated = UnitService(db).update_unit(unit.id, UnitUpdate(street_name="Rua Nova"), engineer)
    assert updated.street_name == "Rua Nova"

    try:
        UnitService(db).update_unit(unit.id, UnitUpdate(owner_name="Outro Proprietario"), engineer)
    except AppError as exc:
        assert exc.code == "forbidden"
    else:
        raise AssertionError("engineer without units.update_owner must not change owner_name")
