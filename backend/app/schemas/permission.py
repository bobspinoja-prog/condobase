from __future__ import annotations

from pydantic import BaseModel, Field


class PermissionRead(BaseModel):
    code: str
    label: str
    description: str
    group: str


class UserPermissionsRead(BaseModel):
    user_id: int
    permissions: list[str] = Field(default_factory=list)


class UserPermissionsUpdate(BaseModel):
    permissions: list[str] = Field(default_factory=list)
