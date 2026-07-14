from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import normalize_email

UnitStatus = Literal["ativo", "inativo", "alugado", "vazio", "reservado", "em_obra", "em_revisao"]


class UnitBase(BaseModel):
    condominium_id: int
    block_letter: str = Field(min_length=1, max_length=30)
    lot_number: str = Field(min_length=1, max_length=30)
    street_name: str | None = Field(default=None, max_length=160)
    house_number: str | None = Field(default=None, max_length=40)
    resident_name: str | None = Field(default=None, max_length=160)
    owner_name: str | None = Field(default=None, max_length=160)
    landlord_name: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=255)
    notes: str | None = None
    status: UnitStatus = "ativo"

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return normalize_email(str(value)) if value not in (None, "") else None


class UnitCreate(UnitBase):
    pass


class UnitUpdate(BaseModel):
    condominium_id: int | None = None
    block_letter: str | None = Field(default=None, min_length=1, max_length=30)
    lot_number: str | None = Field(default=None, min_length=1, max_length=30)
    street_name: str | None = Field(default=None, max_length=160)
    house_number: str | None = Field(default=None, max_length=40)
    resident_name: str | None = Field(default=None, max_length=160)
    owner_name: str | None = Field(default=None, max_length=160)
    landlord_name: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=255)
    notes: str | None = None
    status: UnitStatus | None = None

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return normalize_email(str(value)) if value not in (None, "") else None


class UnitRead(UnitBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    condominium_name: str | None = None
    created_by_id: int | None = None
    updated_by_id: int | None = None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
