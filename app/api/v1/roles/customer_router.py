from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, rate_limit, require_permissions, require_roles
from app.core.constants import RoleName
from app.models.user import User
from app.schemas.booking import (
    BookingCancelRequest,
    BookingCreateRequest,
    BookingOut,
)
from app.schemas.guest import GuestOut, GuestUpdate
from app.schemas.invoice import InvoiceOut
from app.schemas.payment import PaymentOut
from app.schemas.review import (
    ComplaintCreate,
    ComplaintOut,
    ReviewCreate,
    ReviewOut,
)
from app.services import (
    billing_service,
    booking_service,
    guest_service,
    notification_service,
    payment_service,
    review_service,
)


router = APIRouter(
    dependencies=[Depends(require_roles(RoleName.CUSTOMER.value, RoleName.SUPER_ADMIN.value))]
)


@router.get("/dashboard")
def customer_dashboard(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    bookings = booking_service.list_bookings_for_customer(db, actor)
    invoices = billing_service.list_invoices_for_customer(db, actor)
    notifications = notification_service.list_user_notifications(db, actor.id, limit=10)
    return {
        "total_bookings": len(bookings),
        "upcoming_or_active": [
            BookingOut.model_validate(b).model_dump()
            for b in bookings
            if b.booking_status in {"pending", "confirmed", "checked_in"}
        ],
        "recent_invoices": [InvoiceOut.model_validate(i).model_dump() for i in invoices[:5]],
        "unread_notifications": sum(1 for n in notifications if n.read_at is None),
    }


@router.get("/profile", response_model=GuestOut)
def get_own_profile(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> GuestOut:
    guest = guest_service.get_or_create_guest_for_user(db, actor)
    db.commit()
    db.refresh(guest)
    return GuestOut.model_validate(guest)


@router.patch("/profile", response_model=GuestOut)
def update_own_profile(
    payload: GuestUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> GuestOut:
    guest = guest_service.get_or_create_guest_for_user(db, actor)
    db.flush()
    updated = guest_service.update_guest_profile(
        db, guest.id, payload, actor=actor, allow_staff_notes=False
    )
    return GuestOut.model_validate(updated)


@router.get("/bookings", response_model=List[BookingOut])
def get_own_bookings(
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.view.own")),
) -> List[BookingOut]:
    return [
        BookingOut.model_validate(b)
        for b in booking_service.list_bookings_for_customer(db, actor)
    ]


@router.get("/bookings/{booking_id}", response_model=BookingOut)
def get_own_booking_detail(
    booking_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.view.own")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.get_booking_for_actor(db, booking_id, actor)
    )


@router.post(
    "/bookings",
    response_model=BookingOut,
    status_code=201,
    dependencies=[Depends(rate_limit("public_booking", max_attempts=20))],
)
def create_own_booking(
    payload: BookingCreateRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.create")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.create_customer_booking(db, payload, actor)
    )


@router.post("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_own_booking(
    booking_id: int,
    payload: Optional[BookingCancelRequest] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.cancel")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.cancel_booking(db, booking_id, payload or BookingCancelRequest(), actor)
    )


@router.get("/invoices", response_model=List[InvoiceOut])
def get_own_invoices(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> List[InvoiceOut]:
    return [
        InvoiceOut.model_validate(i)
        for i in billing_service.list_invoices_for_customer(db, actor)
    ]


@router.get("/bills")
def get_own_bills(
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.view.own")),
) -> List[dict]:
    return billing_service.list_bills_for_customer(db, actor)


@router.get("/payments", response_model=List[PaymentOut])
def get_own_payments(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> List[PaymentOut]:
    return [
        PaymentOut.model_validate(p)
        for p in payment_service.list_payments_for_customer(db, actor)
    ]


@router.post("/reviews", response_model=ReviewOut, status_code=201)
def submit_review(
    payload: ReviewCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> ReviewOut:
    return ReviewOut.model_validate(review_service.submit_review(db, payload, actor))


@router.post("/complaints", response_model=ComplaintOut, status_code=201)
def submit_complaint(
    payload: ComplaintCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> ComplaintOut:
    return ComplaintOut.model_validate(
        review_service.submit_complaint(db, payload, actor)
    )
