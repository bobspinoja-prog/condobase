from pathlib import Path

from app.services.backup_service import BackupService
from app.services.export_service import ExportService
from app.services.setup_service import SetupService
from app.services.user_service import UserService


class FakeApi:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def get(self, path, params=None):
        self.calls.append(("get", path, params))
        return []

    def post(self, path, data=None):
        self.calls.append(("post", path, data))
        return {"filename": "backup.json"}

    def put(self, path, data=None):
        self.calls.append(("put", path, data))
        return data

    def patch(self, path, data=None):
        self.calls.append(("patch", path, data))
        return data

    def download(self, path, params=None):
        self.calls.append(("download", path, params))
        return b"data"


def test_setup_and_user_services_use_enterprise_endpoints() -> None:
    api = FakeApi()

    SetupService(api).status()
    SetupService(api).create_admin({"email": "admin@condobase.local"})
    UserService(api).list_users()
    UserService(api).set_active(10, False)

    assert ("get", "/setup/status", None) in api.calls
    assert ("post", "/setup/create-admin", {"email": "admin@condobase.local"}) in api.calls
    assert ("get", "/users", {"limit": 500}) in api.calls
    assert ("patch", "/users/10/status", {"is_active": False}) in api.calls


def test_export_and_backup_services_write_downloads(tmp_path: Path) -> None:
    api = FakeApi()

    excel_path = ExportService(api).export_excel(tmp_path / "units.xlsx")
    backup = BackupService(api).create_backup()
    backup_path = BackupService(api).download_backup(backup["filename"], tmp_path / backup["filename"])

    assert excel_path.read_bytes() == b"data"
    assert backup_path.read_bytes() == b"data"
    assert ("download", "/exports/units.xlsx", None) in api.calls
    assert ("download", "/backups/backup.json", None) in api.calls
