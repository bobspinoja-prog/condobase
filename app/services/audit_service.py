from __future__ import annotations

from app.api_client import ApiClient


class AuditService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def list_logs(
        self,
        entity_type: str | None = None,
        entity_id: str | int | None = None,
        limit: int = 100,
    ) -> list[dict]:
        params: dict = {"limit": limit}
        if entity_type:
            params["entity_type"] = entity_type
        if entity_id is not None:
            params["entity_id"] = str(entity_id)
        return self.api.get("/audit/logs", params=params)
