from __future__ import annotations

import logging
from typing import Any

from app.api_client import ApiClient
from app.models import Unit
from app.services.condominium_service import CondominiumService
from app.utils.formatters import clean_payload, status_from_api, status_to_api

logger = logging.getLogger(__name__)


class UnitService:
    def __init__(self, api: ApiClient, condominium_service: CondominiumService) -> None:
        self.api = api
        self.condominium_service = condominium_service
        self._condominiums_cache: list[dict[str, Any]] = []

    def list_units(self, filters: dict[str, Any] | None = None) -> list[Unit]:
        filters = filters or {}
        data = self.api.get("/units", params=filters)
        return self._units_from_api(data)

    def search_units(
        self,
        term: str = "",
        condominium: str | None = None,
        status: str | None = None,
    ) -> list[Unit]:
        params: dict[str, Any] = {"q": term}
        if condominium:
            params["condominium"] = condominium
        if status:
            params["status"] = status_to_api(status)
        data = self.api.get("/units/search", params=params)
        logger.info("Pesquisa de unidades executada")
        return self._units_from_api(data)

    def get_unit(self, unit_id: int) -> Unit:
        data = self.api.get(f"/units/{unit_id}")
        return self._unit_from_api(data, self._condominium_map())

    def create_unit(self, data: dict[str, Any]) -> Unit:
        payload = self._payload_to_api(data)
        created = self.api.post("/units", payload)
        logger.info("Unidade cadastrada via API")
        return self._unit_from_api(created, self._condominium_map())

    def update_unit(self, unit_id: int, data: dict[str, Any]) -> Unit:
        payload = self._payload_to_api(data, partial=True)
        updated = self.api.put(f"/units/{unit_id}", payload)
        logger.info("Unidade atualizada via API: %s", unit_id)
        return self._unit_from_api(updated, self._condominium_map())

    def deactivate_unit(self, unit_id: int) -> Unit:
        updated = self.api.put(f"/units/{unit_id}", {"status": "inativo"})
        logger.info("Unidade desativada via API: %s", unit_id)
        return self._unit_from_api(updated, self._condominium_map())

    def list_condominiums(self) -> list[str]:
        return [item["name"] for item in self.list_condominium_records()]

    def list_condominium_records(self) -> list[dict[str, Any]]:
        self._condominiums_cache = self.condominium_service.list_condominiums(active_only=True)
        return self._condominiums_cache

    def condominium_id_by_name(self, name: str) -> int | None:
        for item in self.list_condominium_records():
            if item["name"] == name:
                return int(item["id"])
        return None

    def _units_from_api(self, rows: list[dict[str, Any]]) -> list[Unit]:
        condo_map = self._condominium_map()
        return [self._unit_from_api(row, condo_map) for row in rows]

    def _condominium_map(self) -> dict[int, str]:
        if not self._condominiums_cache:
            self._condominiums_cache = self.condominium_service.list_condominiums(active_only=False)
        return {int(item["id"]): item["name"] for item in self._condominiums_cache}

    @staticmethod
    def _unit_from_api(data: dict[str, Any], condominium_map: dict[int, str]) -> Unit:
        condominium_id = data.get("condominium_id")
        condominium_name = data.get("condominium_name") or condominium_map.get(int(condominium_id or 0), "")
        return Unit(
            id=data.get("id"),
            condominium_id=condominium_id,
            condominium=condominium_name,
            block_letter=data.get("block_letter") or "",
            lot_number=data.get("lot_number") or "",
            street_name=data.get("street_name") or "",
            house_number=data.get("house_number") or "",
            resident_name=data.get("resident_name") or "",
            owner_name=data.get("owner_name") or "",
            landlord_name=data.get("landlord_name") or "",
            phone=data.get("phone") or "",
            email=data.get("email") or "",
            notes=data.get("notes") or "",
            status=status_from_api(data.get("status")),
            created_at=data.get("created_at") or "",
            updated_at=data.get("updated_at") or "",
        )

    def _payload_to_api(self, data: dict[str, Any], partial: bool = False) -> dict[str, Any]:
        payload = clean_payload(data)
        if "condominium" in payload and "condominium_id" not in payload:
            payload["condominium_id"] = self.condominium_id_by_name(str(payload.pop("condominium") or ""))
        else:
            payload.pop("condominium", None)
        if payload.get("block_letter"):
            payload["block_letter"] = str(payload["block_letter"]).upper()
        if payload.get("lot_number") is not None:
            payload["lot_number"] = str(payload["lot_number"])
        if "status" in payload:
            payload["status"] = status_to_api(str(payload["status"]))
        if partial:
            payload = {key: value for key, value in payload.items() if value is not None}
        return payload

