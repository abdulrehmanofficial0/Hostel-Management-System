from datetime import timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.constants import (
    BookingStatus,
    FolioItemType,
    FolioStatus,
    HousekeepingTaskStatus,
    HousekeepingTaskType,
    Priority,
    RoomOperationalStatus,
)
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.booking import Booking, BookingStatusHistory
from app.models.housekeeping import HousekeepingTask
from app.models.invoice import Invoice
from app.models.user import User
from app.repositories.booking_repository import get_booking_by_id
from app.repositories.room_repository import lock_rooms_for_update
from app.schemas.checkin_checkout import CheckOutRequest
from app.schemas.payment import PaymentCreate
from app.services.audit_service import record_audit_log
from app.services.billing_service import (
    add_folio_item,
    get_or_create_folio_for_booking,
    issue_invoice_for_folio,
    recalculate_folio_balance,
)
from app.services.payment_service import record_payment
from app.utils.date_time import utc_now_naive
from app.utils.money import ZERO, to_decimal


def perform_check_out(
    db: Session,
    booking_id: int,
    payload: CheckOutRequest,
    actor: User,
) -> tuple[Booking, Invoice]:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    if booking.booking_status != BookingStatus.CHECKED_IN.value:
        raise ConflictError(
            f"Checkout requires a checked-in booking (current status: {booking.booking_status})"
        )

    folio = get_or_create_folio_for_booking(db, booking)

    discount = to_decimal(payload.discount_amount)
    if discount > ZERO:
        add_folio_item(
            db,
            folio_id=folio.id,
            item_type=FolioItemType.DISCOUNT.value,
            description="Checkout approved discount",
            quantity=Decimal("1.00"),
            unit_price=discount,
            tax_amount=ZERO,
            source_reference=f"checkout:{booking.id}",
            actor_id=actor.id,
            commit=False,
        )

    balance = recalculate_folio_balance(db, folio.id)
    pay_amount = to_decimal(payload.payment_amount)
    if pay_amount > ZERO:
        record_payment(
            db,
            PaymentCreate(
                folio_id=folio.id,
                amount=pay_amount,
                method=payload.payment_method,
                provider_reference=payload.provider_reference,
            ),
            actor=actor,
            commit=False,
        )
        balance = recalculate_folio_balance(db, folio.id)

    if balance > ZERO and not payload.allow_outstanding_balance:
        raise ValidationDomainError(
            f"Outstanding folio balance ({balance}) must be settled before checkout unless policy allows credit"
        )

    now = utc_now_naive()
    if balance <= ZERO:
        folio.folio_status = FolioStatus.CLOSED.value
        folio.closed_at = now

    invoice = issue_invoice_for_folio(db, folio.id, actor_id=actor.id, commit=False)

    old_status = booking.booking_status
    booking.booking_status = BookingStatus.CHECKED_OUT.value
    booking.checked_out_at = now

    room_ids = [br.room_id for br in booking.booking_rooms]
    locked_rooms = lock_rooms_for_update(db, room_ids)
    for room in locked_rooms:
        room.operational_status = RoomOperationalStatus.DIRTY.value
        db.add(
            HousekeepingTask(
                room_id=room.id,
                booking_id=booking.id,
                task_type=HousekeepingTaskType.CHECKOUT_CLEANING.value,
                priority=Priority.HIGH.value,
                task_status=HousekeepingTaskStatus.PENDING.value,
                due_at=now + timedelta(hours=2),
                notes=f"Auto-created on checkout of {booking.booking_reference}",
            )
        )

    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=old_status,
            new_status=BookingStatus.CHECKED_OUT.value,
            changed_by=actor.id,
            reason=payload.notes or "Guest checked out",
        )
    )
    record_audit_log(
        db,
        user_id=actor.id,
        action="booking.checked_out",
        entity_type="booking",
        entity_id=booking.id,
        before_data={"status": old_status},
        after_data={
            "status": BookingStatus.CHECKED_OUT.value,
            "invoice_number": invoice.invoice_number,
            "remaining_balance": str(balance),
        },
    )
    db.commit()
    db.refresh(invoice)
    return (get_booking_by_id(db, booking.id) or booking), invoice
