from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.unit import Unit
from app.models.user import User
from app.schemas.unit import UnitCreate, UnitRead, UnitStatus, UnitUpdate
from app.services.unit_service import UnitService
from app.utils.dependencies import client_ip, get_current_user, require_permissions

router = APIRouter(prefix="/units", tags=["Units"])

@router.get("", response_model=list[UnitRead])
def list_units(
    skip: int = 0,
    limit: int = 100,
    condominium_id: int | None = None,
    status: UnitStatus | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("units.view")),
) -> list[Unit]:
    return UnitService(db).list_units(
        current_user,
        skip=skip,
        limit=limit,
        condominium_id=condominium_id,
        status=status,
    )


@router.get("/search", response_model=list[UnitRead])
def search_units(
    q: str | None = None,
    condominium: str | None = None,
    block_letter: str | None = None,
    lot_number: str | None = None,
    street_name: str | None = None,
    house_number: str | None = None,
    resident_name: str | None = None,
    owner_name: str | None = None,
    landlord_name: str | None = None,
    phone: str | None = None,
    email: str | None = None,
    notes: str | None = None,
    status: UnitStatus | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("units.search")),
) -> list[Unit]:
    return UnitService(db).search_units(
        current_user,
        q=q,
        condominium=condominium,
        block_letter=block_letter,
        lot_number=lot_number,
        street_name=street_name,
        house_number=house_number,
        resident_name=resident_name,
        owner_name=owner_name,
        landlord_name=landlord_name,
        phone=phone,
        email=email,
        notes=notes,
        status=status,
        skip=skip,
        limit=limit,
    )


@router.get("/{unit_id}", response_model=UnitRead)
def get_unit(
    unit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("units.view")),
) -> Unit:
    return UnitService(db).get_unit(unit_id, current_user)


@router.post("", response_model=UnitRead, status_code=status.HTTP_201_CREATED)
def create_unit(
    payload: UnitCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("units.create")),
) -> Unit:
    return UnitService(db).create_unit(payload, current_user, client_ip(request))


@router.put("/{unit_id}", response_model=UnitRead)
def update_unit(
    unit_id: int,
    payload: UnitUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Unit:
    return UnitService(db).update_unit(unit_id, payload, current_user, client_ip(request))


@router.delete("/{unit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_unit(
    unit_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("units.deactivate")),
) -> Response:
    UnitService(db).delete_unit(unit_id, current_user, client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
