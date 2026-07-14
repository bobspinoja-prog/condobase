from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.permission import UserPermissionsRead, UserPermissionsUpdate
from app.schemas.user import UserCreate, UserRead, UserStatusUpdate, UserUpdate
from app.services.user_service import UserService
from app.utils.dependencies import client_ip, require_permissions

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=list[UserRead])
def list_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> list[User]:
    return UserService(db).list_users(current_user, skip=skip, limit=limit)


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> User:
    return UserService(db).create_user(payload, current_user, client_ip(request))


@router.get("/{user_id}", response_model=UserRead)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> User:
    return UserService(db).get_user(user_id, current_user)


@router.get("/{user_id}/permissions", response_model=UserPermissionsRead)
def get_user_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> UserPermissionsRead:
    permissions = UserService(db).get_permissions(user_id, current_user)
    return UserPermissionsRead(user_id=user_id, permissions=permissions)


@router.put("/{user_id}/permissions", response_model=UserRead)
def update_user_permissions(
    user_id: int,
    payload: UserPermissionsUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> User:
    return UserService(db).update_permissions(user_id, payload, current_user, client_ip(request))


@router.put("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> User:
    return UserService(db).update_user(user_id, payload, current_user, client_ip(request))


@router.patch("/{user_id}/status", response_model=UserRead)
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> User:
    return UserService(db).update_status(user_id, payload.is_active, current_user, client_ip(request))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("users.manage")),
) -> Response:
    UserService(db).delete_user(user_id, current_user, client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
