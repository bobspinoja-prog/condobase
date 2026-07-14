from __future__ import annotations

from app.api_client import ApiClient


class SetupService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def status(self) -> dict:
        return self.api.get("/setup/status")

    def create_admin(self, data: dict) -> dict:
        return self.api.post("/setup/create-admin", data)
