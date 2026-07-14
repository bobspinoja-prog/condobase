from __future__ import annotations

from app.api_client import ApiClient


class DashboardService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def get_summary(self) -> dict[str, int]:
        return self.api.get("/dashboard/summary")

