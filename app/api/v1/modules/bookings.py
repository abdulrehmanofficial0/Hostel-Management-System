from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_permissions
from app.models.user import User
from app.schemas.booking import (
    BookingCancelRequest,
    BookingCreateRequest,
    BookingModifyRequest,
    BookingOut,
)
from app.services import booking_service


router = APIRouter()


@router.get("", response_model=List[BookingOut])
def list_bookings(
    status_filter: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("booking.view")),
) -> List[BookingOut]:
    return [
        BookingOut.model_validate(b)
        for b in booking_service.list_hotel_bookings(db, status_filter=status_filter, limit=limit)
    ]


@router.post("", response_model=BookingOut, status_code=201)
def create_booking(
    payload: BookingCreateRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.create")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.create_customer_booking(db, payload, actor)
    )


@router.get("/{booking_id}", response_model=BookingOut)
def get_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.get_booking_for_actor(db, booking_id, actor)
    )


@router.patch("/{booking_id}", response_model=BookingOut)
def modify_booking(
    booking_id: int,
    payload: BookingModifyRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.modify")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.modify_booking(db, booking_id, payload, actor)
    )


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    payload: Optional[BookingCancelRequest] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.cancel")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.cancel_booking(db, booking_id, payload or BookingCancelRequest(), actor)
    )
