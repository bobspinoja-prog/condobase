from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.condominium import Condominium
from app.models.user import User
from app.schemas.condominium import CondominiumCreate, CondominiumRead, CondominiumUpdate
from app.services.condominium_service import CondominiumService
from app.utils.dependencies import client_ip, get_current_user, require_roles

router = APIRouter(prefix="/condominiums", tags=["Condominiums"])

WRITE_ROLES = ("admin",)


@router.get("", response_model=list[CondominiumRead])
def list_condominiums(
    active_only: bool = False,
    organization_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Condominium]:
    return CondominiumService(db).list_condominiums(
        current_user,
        active_only=active_only,
        skip=skip,
        limit=limit,
        organization_id=organization_id,
    )


@router.post("", response_model=CondominiumRead, status_code=status.HTTP_201_CREATED)
def create_condominium(
    payload: CondominiumCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> Condominium:
    return CondominiumService(db).create_condominium(payload, current_user, client_ip(request))


@router.get("/{condominium_id}", response_model=CondominiumRead)
def get_condominium(
    condominium_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Condominium:
    return CondominiumService(db).get_condominium(condominium_id, current_user)


@router.put("/{condominium_id}", response_model=CondominiumRead)
def update_condominium(
    condominium_id: int,
    payload: CondominiumUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> Condominium:
    return CondominiumService(db).update_condominium(condominium_id, payload, current_user, client_ip(request))


@router.delete("/{condominium_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_condominium(
    condominium_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
) -> Response:
    CondominiumService(db).delete_condominium(condominium_id, current_user, client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
