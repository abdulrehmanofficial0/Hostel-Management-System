from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import RoleName
from app.models.user import User
from app.schemas.invoice import GuestFolioOut
from app.schemas.payment import (
    ExpenseCreate,
    ExpenseOut,
    PaymentOut,
    RefundOut,
)
from app.services import payment_service, report_service


router = APIRouter(
    dependencies=[
        Depends(
            require_roles(
                RoleName.ACCOUNTANT.value,
                RoleName.HOTEL_MANAGER.value,
                RoleName.SUPER_ADMIN.value,
            )
        )
    ]
)


@router.get("/dashboard")
def accountant_dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.finance.view")),
) -> dict:
    today = date.today()
    summary = report_service.get_revenue_summary(db, today - timedelta(days=30), today)
    outstanding = report_service.get_outstanding_folios(db)
    return {
        "revenue_30d": summary.model_dump(),
        "outstanding_folios_count": len(outstanding),
        "total_outstanding_amount": str(sum(f.balance for f in outstanding)),
    }


@router.get("/payments", response_model=List[PaymentOut])
def get_payments(
    reconciled: Optional[bool] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("payment.view")),
) -> List[PaymentOut]:
    return [
        PaymentOut.model_validate(p)
        for p in payment_service.list_payments(db, reconciled=reconciled)
    ]


@router.post("/payments/{payment_id}/reconcile", response_model=PaymentOut)
def reconcile_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("payment.reconcile")),
) -> PaymentOut:
    return PaymentOut.model_validate(
        payment_service.reconcile_payment(db, payment_id, actor)
    )


@router.get("/expenses", response_model=List[ExpenseOut])
def get_expenses(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("expense.manage")),
) -> List[ExpenseOut]:
    return [ExpenseOut.model_validate(e) for e in payment_service.list_expenses(db)]


@router.post("/expenses", response_model=ExpenseOut, status_code=201)
def create_expense(
    payload: ExpenseCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("expense.manage")),
) -> ExpenseOut:
    return ExpenseOut.model_validate(payment_service.create_expense(db, payload, actor))


@router.get("/reports/revenue")
def revenue_report(
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.finance.view")),
) -> dict:
    return report_service.get_revenue_summary(db, start_date, end_date).model_dump()


@router.get("/reports/outstanding", response_model=List[GuestFolioOut])
def outstanding_balances_report(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.finance.view")),
) -> List[GuestFolioOut]:
    return [GuestFolioOut.model_validate(f) for f in report_service.get_outstanding_folios(db)]


@router.get("/reports/refunds", response_model=List[RefundOut])
def refunds_report(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.finance.view")),
) -> List[RefundOut]:
    return [RefundOut.model_validate(r) for r in payment_service.list_refunds(db)]
