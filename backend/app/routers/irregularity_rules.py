from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.irregularity_rule import IrregularityRule
from app.models.user import User
from app.schemas.inspection import IrregularityRuleCreate, IrregularityRuleRead, IrregularityRuleUpdate
from app.services.irregularity_rule_service import IrregularityRuleService
from app.utils.dependencies import client_ip, require_permissions

router = APIRouter(prefix="/irregularity-rules", tags=["Irregularity Rules"])


@router.get("", response_model=list[IrregularityRuleRead])
def list_irregularity_rules(
    active_only: bool = True,
    category: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inspections.view")),
) -> list[IrregularityRule]:
    return IrregularityRuleService(db).list_rules(current_user, active_only=active_only, category=category)


@router.post("", response_model=IrregularityRuleRead, status_code=status.HTTP_201_CREATED)
def create_irregularity_rule(
    payload: IrregularityRuleCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("irregularity_rules.manage")),
) -> IrregularityRule:
    return IrregularityRuleService(db).create_rule(payload.model_dump(), current_user, client_ip(request))


@router.put("/{rule_id}", response_model=IrregularityRuleRead)
def update_irregularity_rule(
    rule_id: int,
    payload: IrregularityRuleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("irregularity_rules.manage")),
) -> IrregularityRule:
    data = payload.model_dump(exclude_unset=True)
    return IrregularityRuleService(db).update_rule(rule_id, data, current_user, client_ip(request))


@router.post("/{rule_id}/deactivate", response_model=IrregularityRuleRead)
def deactivate_irregularity_rule(
    rule_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("irregularity_rules.manage")),
) -> IrregularityRule:
    return IrregularityRuleService(db).deactivate_rule(rule_id, current_user, client_ip(request))
