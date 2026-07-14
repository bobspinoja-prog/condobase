from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    BootstrapStatusResponse,
    FirstAdminCreate,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenResponse,
)
from app.schemas.user import UserRead
from app.services.auth_service import AuthService
from app.utils.dependencies import client_ip, get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.get("/bootstrap/status", response_model=BootstrapStatusResponse)
def bootstrap_status(db: Session = Depends(get_db)) -> dict[str, bool]:
    return AuthService(db).bootstrap_status()


@router.post("/bootstrap/admin", response_model=UserRead)
def create_first_admin(payload: FirstAdminCreate, request: Request, db: Session = Depends(get_db)) -> User:
    return AuthService(db).create_first_admin(payload, client_ip(request))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    return AuthService(db).login(payload.email, payload.password, client_ip(request), request.headers.get("user-agent"))


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    return AuthService(db).refresh(payload.refresh_token, client_ip(request), request.headers.get("user-agent"))


@router.post("/logout", status_code=204)
def logout(
    payload: LogoutRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    AuthService(db).logout(current_user, payload.refresh_token, payload.all_sessions, client_ip(request))


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
