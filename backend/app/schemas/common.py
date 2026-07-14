from __future__ import annotations

import re

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(value: str) -> str:
    email = value.strip().casefold()
    if not EMAIL_PATTERN.match(email):
        raise ValueError("E-mail invalido.")
    if len(email) > 255:
        raise ValueError("E-mail deve ter no maximo 255 caracteres.")
    return email
