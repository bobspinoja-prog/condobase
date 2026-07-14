from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import normalize_email

Role = Literal["admin", "engenharia", "consulta"]

ROLE_ALIASES = {
    "administrador": "admin",
    "admin": "admin",
    "engenheiro": "engenharia",
    "engenharia": "engenharia",
    "obra": "engenharia",
    "obras": "engenharia",
    "setor obras": "engenharia",
    "setor de obras": "engenharia",
    "visualizador": "consulta",
    "viewer": "consulta",
    "consulta": "consulta",
    "funcionario": "consulta",
    "funcionário": "consulta",
    "colaborador": "consulta",
}


class UserBase(BaseModel):
    organization_id: int | None = None
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=255)
    role: Role = "consulta"
    is_active: bool = True
    permissions: list[str] | None = None

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(str(value))

    @field_validator("role", mode="before")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        if not isinstance(value, str):
            return value
        return ROLE_ALIASES.get(value.strip().casefold(), value)


class UserCreate(UserBase):
    password: str = Field(min_length=6, max_length=72)


class UserUpdate(BaseModel):
    organization_id: int | None = None
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6, max_length=72)
    permissions: list[str] | None = None

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return normalize_email(str(value)) if value is not None else None

    @field_validator("role", mode="before")
    @classmethod
    def normalize_role(cls, value: str | None) -> str | None:
        if value is None or not isinstance(value, str):
            return value
        return ROLE_ALIASES.get(value.strip().casefold(), value)


class UserStatusUpdate(BaseModel):
    is_active: bool


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None = None
    permissions: list[str] = Field(default_factory=list)
