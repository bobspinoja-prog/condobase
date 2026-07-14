from __future__ import annotations

from pathlib import Path

from app.api_client import ApiClient


class BackupService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def create_backup(self) -> dict:
        return self.api.post("/backups", {})

    def download_backup(self, filename: str, destination: Path) -> Path:
        content = self.api.download(f"/backups/{filename}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        return destination
