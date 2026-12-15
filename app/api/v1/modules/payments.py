from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.payment import PaymentCreate, PaymentOut
from app.services import payment_service


router = APIRouter()


@router.get("", response_model=List[PaymentOut])
def list_payments(
    reconciled: Optional[bool] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("payment.view")),
) -> List[PaymentOut]:
    return [
        PaymentOut.model_validate(p)
        for p in payment_service.list_payments(db, reconciled=reconciled)
    ]


@router.post("", response_model=PaymentOut, status_code=201)
def record_payment(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("payment.record")),
) -> PaymentOut:
    return PaymentOut.model_validate(
        payment_service.record_payment(db, payload, actor)
    )


@router.post("/{payment_id}/reconcile", response_model=PaymentOut)
def reconcile_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("payment.reconcile")),
) -> PaymentOut:
    return PaymentOut.model_validate(
        payment_service.reconcile_payment(db, payment_id, actor)
    )
