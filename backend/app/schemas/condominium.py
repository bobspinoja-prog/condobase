from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import normalize_email


class CondominiumBase(BaseModel):
    organization_id: int | None = None
    name: str = Field(min_length=2, max_length=160)
    description: str | None = None
    address: str | None = Field(default=None, max_length=200)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, min_length=2, max_length=2)
    zip_code: str | None = Field(default=None, max_length=20)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=255)
    notes: str | None = None
    is_active: bool = True

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return normalize_email(str(value)) if value not in (None, "") else None


class CondominiumCreate(CondominiumBase):
    pass


class CondominiumUpdate(BaseModel):
    organization_id: int | None = None
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = None
    address: str | None = Field(default=None, max_length=200)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, min_length=2, max_length=2)
    zip_code: str | None = Field(default=None, max_length=20)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=255)
    notes: str | None = None
    is_active: bool | None = None

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return normalize_email(str(value)) if value not in (None, "") else None


class CondominiumRead(CondominiumBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_id: str
    organization_id: int
    created_at: datetime
    updated_at: datetime
