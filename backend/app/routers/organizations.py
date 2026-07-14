from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.organization import Organization
from app.models.user import User
from app.schemas.organization import OrganizationCreate, OrganizationRead, OrganizationUpdate
from app.services.organization_service import OrganizationService
from app.utils.dependencies import client_ip, require_roles

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("", response_model=list[OrganizationRead])
def list_organizations(
    active_only: bool = False,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("admin")),
) -> list[Organization]:
    return OrganizationService(db).list_organizations(active_only=active_only, skip=skip, limit=limit)


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
) -> Organization:
    return OrganizationService(db).create_organization(payload, current_user, client_ip(request))


@router.get("/{organization_id}", response_model=OrganizationRead)
def get_organization(
    organization_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("admin")),
) -> Organization:
    return OrganizationService(db).get_organization(organization_id)


@router.put("/{organization_id}", response_model=OrganizationRead)
def update_organization(
    organization_id: int,
    payload: OrganizationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
) -> Organization:
    return OrganizationService(db).update_organization(organization_id, payload, current_user, client_ip(request))


@router.delete("/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_organization(
    organization_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
) -> Response:
    OrganizationService(db).delete_organization(organization_id, current_user, client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
