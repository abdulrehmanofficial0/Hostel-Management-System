from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.booking import BookingOut
from app.schemas.checkin_checkout import CheckInRequest, CheckOutRequest
from app.schemas.invoice import InvoiceOut
from app.services import checkin_service, checkout_service


router = APIRouter()


@router.post("/check-in/{booking_id}", response_model=BookingOut)
def check_in(
    booking_id: int,
    payload: Optional[CheckInRequest] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("checkin.perform")),
) -> BookingOut:
    return BookingOut.model_validate(
        checkin_service.perform_check_in(db, booking_id, payload or CheckInRequest(), actor)
    )


@router.post("/check-out/{booking_id}")
def check_out(
    booking_id: int,
    payload: Optional[CheckOutRequest] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("checkout.perform")),
) -> dict:
    booking, invoice = checkout_service.perform_check_out(
        db, booking_id, payload or CheckOutRequest(), actor
    )
    return {
        "booking": BookingOut.model_validate(booking).model_dump(),
        "invoice": InvoiceOut.model_validate(invoice).model_dump(),
    }
