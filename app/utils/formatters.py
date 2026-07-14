from __future__ import annotations

from typing import Any

STATUS_API_TO_DISPLAY = {
    "ativo": "ativo",
    "inativo": "inativo",
    "alugado": "alugado",
    "vazio": "vazio",
    "reservado": "reservado",
    "em_obra": "em obra",
    "em obra": "em obra",
    "em_revisao": "em revisão",
    "em revisão": "em revisão",
}

STATUS_DISPLAY_TO_API = {display: api for api, display in STATUS_API_TO_DISPLAY.items()}
STATUS_DISPLAY_TO_API["em obra"] = "em_obra"
STATUS_DISPLAY_TO_API["em revisão"] = "em_revisao"


def status_from_api(value: str | None) -> str:
    if not value:
        return "ativo"
    return STATUS_API_TO_DISPLAY.get(value, value.replace("_", " "))


def status_to_api(value: str | None) -> str:
    if not value:
        return "ativo"
    normalized = value.strip().casefold()
    return STATUS_DISPLAY_TO_API.get(normalized, normalized.replace(" ", "_"))


def clean_payload(data: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        if isinstance(value, str):
            value = value.strip()
            if value == "":
                value = None
        cleaned[key] = value
    return cleaned


def friendly_api_message(message: str, code: str | None = None, status_code: int | None = None) -> str:
    if status_code == 401:
        return "Sessão expirada. Faça login novamente."
    if status_code == 403:
        return "Você não tem permissão para executar esta ação."
    if code == "duplicate_unit":
        return "Já existe uma unidade com este condomínio, quadra e lote."
    if "duplicate" in (code or ""):
        return "Já existe um registro com os mesmos dados."
    return message or "Erro inesperado ao comunicar com o servidor CondoBase."
