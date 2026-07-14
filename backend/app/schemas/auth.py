from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import normalize_email
from app.schemas.user import UserRead


class BootstrapStatusResponse(BaseModel):
    admin_exists: bool
    can_create_first_admin: bool


class FirstAdminCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=255)
    password: str = Field(min_length=6, max_length=72)
    organization_name: str = Field(default="Organizacao principal", min_length=2, max_length=160)
    organization_description: str | None = None

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(str(value))


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(str(value))


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, min_length=20)
    all_sessions: bool = False


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class MeResponse(UserRead):
    pass
