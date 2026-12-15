from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.payment import (
    RefundApproveRequest,
    RefundOut,
    RefundRequestCreate,
)
from app.services import payment_service


router = APIRouter()


@router.get("", response_model=List[RefundOut])
def list_refunds(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("payment.view")),
) -> List[RefundOut]:
    return [RefundOut.model_validate(r) for r in payment_service.list_refunds(db)]


@router.post("", response_model=RefundOut, status_code=201)
def request_refund(
    payload: RefundRequestCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("payment.refund.request")),
) -> RefundOut:
    return RefundOut.model_validate(payment_service.request_refund(db, payload, actor))


@router.post("/{refund_id}/approve", response_model=RefundOut)
def approve_refund(
    refund_id: int,
    payload: RefundApproveRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("payment.refund.approve")),
) -> RefundOut:
    return RefundOut.model_validate(
        payment_service.approve_or_reject_refund(db, refund_id, payload, actor)
    )
