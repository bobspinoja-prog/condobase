from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.services.dashboard_service import DashboardService
from app.utils.dependencies import require_permissions

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("dashboard.view")),
) -> dict[str, int]:
    return DashboardService(db).summary(current_user)
