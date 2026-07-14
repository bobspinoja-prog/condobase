from __future__ import annotations

from pathlib import Path

from app.api_client import ApiClient


class ExportService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def export_excel(self, destination: Path) -> Path:
        content = self.api.download("/exports/units.xlsx")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        return destination

    def export_csv(self, destination: Path) -> Path:
        content = self.api.download("/exports/units.csv")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        return destination
