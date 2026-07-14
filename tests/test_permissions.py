from app.permissions import (
    can_backup,
    can_export,
    can_import,
    can_manage_units,
    can_manage_users,
    normalize_role,
)


def test_role_aliases_and_permissions() -> None:
    assert normalize_role("editor") == "engenharia"
    assert can_manage_users("admin")
    assert can_backup("admin")
    assert can_manage_units("engenharia")
    assert can_import("engenharia")
    assert can_export("engenharia")
    assert not can_manage_units("consulta")
    assert not can_export("consulta")
