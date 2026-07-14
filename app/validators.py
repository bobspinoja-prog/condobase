from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.config import DEFAULT_STATUS, STATUS_OPTIONS

LEGACY_STATUS_OPTIONS = STATUS_OPTIONS

UNIT_FIELDS = (
    "condominium",
    "block_letter",
    "lot_number",
    "street_name",
    "house_number",
    "resident_name",
    "owner_name",
    "landlord_name",
    "phone",
    "email",
    "notes",
    "status",
)

SEARCH_STOP_WORDS = {
    "quadra",
    "q",
    "lote",
    "lt",
    "lot",
    "bloco",
    "block",
}


class ValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


def normalize_text(value: Any) -> str:
    text = "" if value is None else str(value)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return text.strip().casefold()


def compact_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", normalize_text(value))


def clean_string(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def normalize_status(value: Any) -> str:
    raw = clean_string(value) or DEFAULT_STATUS
    normalized = normalize_text(raw)
    for status in STATUS_OPTIONS:
        if normalize_text(status) == normalized:
            return status
    if normalized == "em revisao":
        return "em revis\u00e3o"
    if normalized in {"obra", "emobra", "em obras", "emobras"}:
        return "em obra"
    return raw.casefold()


def normalize_unit_data(data: dict[str, Any]) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for field in UNIT_FIELDS:
        normalized[field] = clean_string(data.get(field, ""))

    normalized["block_letter"] = normalized["block_letter"].upper()
    normalized["status"] = normalize_status(normalized.get("status"))
    return normalized


def validate_unit_data(data: dict[str, Any]) -> dict[str, str]:
    normalized = normalize_unit_data(data)
    errors: list[str] = []

    if not normalized["condominium"]:
        errors.append("Condominio e obrigatorio.")
    if not normalized["block_letter"]:
        errors.append("Quadra e obrigatoria.")
    elif not re.fullmatch(r"[A-Z]{1,4}", normalized["block_letter"]):
        errors.append("Quadra deve conter de 1 a 4 letras.")
    if not normalized["lot_number"]:
        errors.append("Lote e obrigatorio.")

    email = normalized["email"]
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors.append("E-mail invalido.")

    phone = normalized["phone"]
    if phone:
        digits = re.sub(r"\D", "", phone)
        if not re.fullmatch(r"[\d\s()+\-\.]+", phone) or not 8 <= len(digits) <= 13:
            errors.append("Telefone invalido. Use um formato telefonico brasileiro.")

    if normalized["status"] not in LEGACY_STATUS_OPTIONS:
        allowed = ", ".join(LEGACY_STATUS_OPTIONS)
        errors.append(f"Status invalido. Use: {allowed}.")

    if errors:
        raise ValidationError(errors)
    return normalized


def parse_block_lot_query(term: str) -> tuple[str, str] | None:
    text = clean_string(term)
    if not text:
        return None

    normalized = normalize_text(text).upper()
    normalized = re.sub(r"[\-_/,:;]+", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()

    patterns = (
        r"\bQUADRA\s+([A-Z]{1,4})\s+(?:LOTE|LT|LOT)\s+([A-Z0-9][A-Z0-9.\-\/]*)\b",
        r"\b(?:LOTE|LT|LOT)\s+([A-Z0-9][A-Z0-9.\-\/]*)\s+QUADRA\s+([A-Z]{1,4})\b",
        r"^([A-Z]{1,4})\s+([A-Z0-9][A-Z0-9.\-\/]*)$",
        r"^([A-Z]{1,4})(\d[A-Z0-9.\-\/]*)$",
        r"^(\d[A-Z0-9.\-\/]*)\s+([A-Z]{1,4})$",
    )

    for index, pattern in enumerate(patterns):
        match = re.search(pattern, normalized)
        if not match:
            continue
        first, second = match.group(1), match.group(2)
        if index in (1, 4):
            return second.upper(), first
        return first.upper(), second

    tokens = re.findall(r"[A-Z]+|\d[A-Z0-9.\-\/]*", normalized)
    tokens = [token for token in tokens if token.casefold() not in SEARCH_STOP_WORDS]
    letters = [token for token in tokens if re.fullmatch(r"[A-Z]{1,4}", token)]
    lots = [token for token in tokens if re.fullmatch(r"\d[A-Z0-9.\-\/]*", token)]

    if letters and lots:
        return letters[0].upper(), lots[0]
    return None


def search_tokens(term: str) -> list[str]:
    normalized = normalize_text(term)
    return [
        token
        for token in re.findall(r"[a-z0-9]+", normalized)
        if token and token not in SEARCH_STOP_WORDS
    ]
