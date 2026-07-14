from app.main import app


def test_enterprise_routes_are_registered() -> None:
    paths = app.openapi()["paths"]

    assert "/setup/status" in paths
    assert "/setup/create-admin" in paths
    assert "/auth/logout" in paths
    assert "/permissions" in paths
    assert "/users/{user_id}/permissions" in paths
    assert "/imports/units/excel" in paths
    assert "/imports/units/excel/preview" in paths
    assert "/exports/units.csv" in paths
    assert "/exports/units.xlsx" in paths
    assert "/backups" in paths
    assert "/backups/{filename}/verify" in paths
    assert "/audit/logs" in paths
