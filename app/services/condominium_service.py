from __future__ import annotations

from app.api_client import ApiClient


class CondominiumService:
    def __init__(self, api: ApiClient) -> None:
        self.api = api

    def list_condominiums(self, active_only: bool = True) -> list[dict]:
        return self.api.get("/condominiums", params={"active_only": active_only, "limit": 500})

    def get_condominium(self, condominium_id: int) -> dict:
        return self.api.get(f"/condominiums/{condominium_id}")

    def create_condominium(self, data: dict) -> dict:
        return self.api.post("/condominiums", data)

    def update_condominium(self, condominium_id: int, data: dict) -> dict:
        return self.api.put(f"/condominiums/{condominium_id}", data)

    def delete_condominium(self, condominium_id: int) -> None:
        self.api.delete(f"/condominiums/{condominium_id}")
