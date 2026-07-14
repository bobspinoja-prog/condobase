from __future__ import annotations

from pathlib import Path

from app.api_client import ApiClient


class ImportService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def import_excel(
        self,
        file_path: Path,
        condominium_id: int | None = None,
        update_existing: bool = False,
    ) -> dict:
        params = {"update_existing": update_existing}
        if condominium_id is not None:
            params["condominium_id"] = condominium_id
        content = file_path.read_bytes()
        return self.api.upload_bytes(
            "/imports/units/excel",
            content,
            params=params,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
