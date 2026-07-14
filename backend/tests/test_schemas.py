import pytest
from pydantic import ValidationError

from app.schemas.unit import UnitCreate
from app.schemas.user import UserCreate


def test_unit_status_accepts_expected_value() -> None:
    unit = UnitCreate(
        condominium_id=1,
        block_letter="A",
        lot_number="101",
        status="em_obra",
    )

    assert unit.status == "em_obra"


def test_unit_status_rejects_unexpected_value() -> None:
    with pytest.raises(ValidationError):
        UnitCreate(
            condominium_id=1,
            block_letter="A",
            lot_number="101",
            status="em_obras",
        )


def test_user_role_accepts_business_aliases() -> None:
    user = UserCreate(
        organization_id=1,
        name="Engenheiro",
        email="engenharia@condobase.local",
        password="admin123",
        role="engenheiro",
    )

    assert user.role == "engenharia"


def test_user_role_rejects_legacy_editor_role() -> None:
    with pytest.raises(ValidationError):
        UserCreate(
            organization_id=1,
            name="Editor",
            email="editor@condobase.local",
            password="admin123",
            role="editor",
        )
