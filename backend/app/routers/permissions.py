from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.permissions import PERMISSION_DEFINITIONS
from app.models.user import User
from app.schemas.permission import PermissionRead
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/permissions", tags=["Permissions"])


@router.get("", response_model=list[PermissionRead])
def list_permissions(_current_user: User = Depends(get_current_user)) -> list[PermissionRead]:
    return [
        PermissionRead(
            code=definition.code,
            label=definition.label,
            description=definition.description,
            group=definition.group,
        )
        for definition in PERMISSION_DEFINITIONS
    ]
