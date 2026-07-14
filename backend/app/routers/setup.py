from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import BootstrapStatusResponse, FirstAdminCreate
from app.schemas.user import UserRead
from app.services.auth_service import AuthService
from app.utils.dependencies import client_ip

router = APIRouter(prefix="/setup", tags=["Setup"])


@router.get("/status", response_model=BootstrapStatusResponse)
def setup_status(db: Session = Depends(get_db)) -> dict[str, bool]:
    return AuthService(db).bootstrap_status()


@router.post("/create-admin", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_admin(payload: FirstAdminCreate, request: Request, db: Session = Depends(get_db)) -> User:
    return AuthService(db).create_first_admin(payload, client_ip(request))
