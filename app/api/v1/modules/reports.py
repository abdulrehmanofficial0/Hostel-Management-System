from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.services import report_service


router = APIRouter()


@router.get("/operations")
def operations_report(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.operations.view")),
) -> dict:
    return report_service.get_operational_summary(db).model_dump()


@router.get("/occupancy")
def occupancy_report(
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.operations.view")),
) -> dict:
    return report_service.get_occupancy_kpis(db, start_date, end_date).model_dump()


@router.get("/revenue")
def revenue_report(
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.finance.view")),
) -> dict:
    return report_service.get_revenue_summary(db, start_date, end_date).model_dump()
