from __future__ import annotations

from app.api_client import ApiClient


class UserService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def list_users(self) -> list[dict]:
        return self.api.get("/users", params={"limit": 500})

    def create_user(self, data: dict) -> dict:
        return self.api.post("/users", data)

    def update_user(self, user_id: int, data: dict) -> dict:
        return self.api.put(f"/users/{user_id}", data)

    def set_active(self, user_id: int, is_active: bool) -> dict:
        return self.api.patch(f"/users/{user_id}/status", {"is_active": is_active})
