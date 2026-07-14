from __future__ import annotations

from app.api_client import ApiClient


class OrganizationService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def list_organizations(self, active_only: bool = True) -> list[dict]:
        return self.api.get("/organizations", params={"active_only": active_only, "limit": 500})
