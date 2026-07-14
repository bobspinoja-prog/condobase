from __future__ import annotations

import mimetypes
from pathlib import Path

from app.api_client import ApiClient

_PHOTO_MIME_FALLBACK = "image/jpeg"


class InspectionService:
    """Desktop API wrapper for the Fiscalizacao module - thin, dict-based, mirrors
    the style of condominium_service.py/backup_service.py rather than converting
    to a typed dataclass (no existing table widget needs a fixed shape for this)."""

    def __init__(self, api: ApiClient) -> None:
        self.api = api

    # Irregularity rules catalog
    def list_rules(self, active_only: bool = True, category: str | None = None) -> list[dict]:
        params: dict = {"active_only": active_only}
        if category:
            params["category"] = category
        return self.api.get("/irregularity-rules", params=params)

    def create_rule(self, data: dict) -> dict:
        return self.api.post("/irregularity-rules", data)

    def update_rule(self, rule_id: int, data: dict) -> dict:
        return self.api.put(f"/irregularity-rules/{rule_id}", data)

    def deactivate_rule(self, rule_id: int) -> dict:
        return self.api.post(f"/irregularity-rules/{rule_id}/deactivate", {})

    # Inspections
    def list_inspections(
        self,
        unit_id: int | None = None,
        status: str | None = None,
        condominium_id: int | None = None,
    ) -> list[dict]:
        params: dict = {}
        if unit_id is not None:
            params["unit_id"] = unit_id
        if status:
            params["status_filter"] = status
        if condominium_id is not None:
            params["condominium_id"] = condominium_id
        return self.api.get("/inspections", params=params)

    def get_inspection(self, inspection_id: int) -> dict:
        return self.api.get(f"/inspections/{inspection_id}")

    def create_inspection(self, data: dict) -> dict:
        return self.api.post("/inspections", data)

    def update_inspection(self, inspection_id: int, data: dict) -> dict:
        return self.api.put(f"/inspections/{inspection_id}", data)

    def set_status(self, inspection_id: int, status: str) -> dict:
        return self.api.post(f"/inspections/{inspection_id}/status", {"status": status})

    # Photos
    def list_photos(self, inspection_id: int) -> list[dict]:
        return self.api.get(f"/inspections/{inspection_id}/photos")

    def upload_photo(self, inspection_id: int, file_path: Path) -> dict:
        content_type = mimetypes.guess_type(file_path.name)[0] or _PHOTO_MIME_FALLBACK
        content = file_path.read_bytes()
        return self.api.upload_bytes(
            f"/inspections/{inspection_id}/photos",
            content,
            params={"original_filename": file_path.name},
            content_type=content_type,
        )

    def download_photo(self, inspection_id: int, photo_id: int, destination: Path) -> Path:
        content = self.api.download(f"/inspections/{inspection_id}/photos/{photo_id}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        return destination

    def delete_photo(self, inspection_id: int, photo_id: int) -> None:
        self.api.delete(f"/inspections/{inspection_id}/photos/{photo_id}")

    # Notifications
    def generate_notification(self, inspection_id: int) -> dict:
        return self.api.post(f"/inspections/{inspection_id}/notifications", {})

    def list_notifications(self, inspection_id: int) -> list[dict]:
        return self.api.get(f"/inspections/{inspection_id}/notifications")

    def list_notifications_for_unit(self, unit_id: int) -> list[dict]:
        return self.api.get("/inspections/notifications", params={"unit_id": unit_id})

    # AI suggestion (opt-in, backend-gated - see AiSuggestionService)
    def suggest_ai(self, inspection_id: int) -> list[dict]:
        return self.api.post(f"/inspections/{inspection_id}/ai-suggest", {})
