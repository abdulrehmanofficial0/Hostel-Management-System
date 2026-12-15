from sqlalchemy.orm import Session

from app.core.constants import BookingStatus, RoomOperationalStatus
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.core.security import encrypt_sensitive_value
from app.models.booking import Booking, BookingStatusHistory
from app.models.guest import GuestDocument
from app.models.user import User
from app.repositories.booking_repository import get_booking_by_id
from app.repositories.room_repository import lock_rooms_for_update
from app.schemas.checkin_checkout import CheckInRequest
from app.services.audit_service import record_audit_log
from app.services.billing_service import get_or_create_folio_for_booking
from app.utils.date_time import utc_now_naive


def perform_check_in(
    db: Session,
    booking_id: int,
    payload: CheckInRequest,
    actor: User,
) -> Booking:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    if booking.booking_status != BookingStatus.CONFIRMED.value:
        raise ConflictError(
            f"Check-in requires a confirmed booking (current status: {booking.booking_status})"
        )

    room_ids = [br.room_id for br in booking.booking_rooms]
    if not room_ids:
        raise ValidationDomainError("Booking has no rooms assigned")

    locked_rooms = lock_rooms_for_update(db, room_ids)
    for room in locked_rooms:
        if room.operational_status != RoomOperationalStatus.AVAILABLE.value:
            raise ConflictError(
                f"Room {room.room_number} is '{room.operational_status}' and not clean/ready for check-in"
            )

    if payload.document_type and payload.document_number:
        db.add(
            GuestDocument(
                guest_id=booking.guest_id,
                document_type=payload.document_type.strip(),
                document_reference_encrypted=encrypt_sensitive_value(
                    payload.document_number.strip()
                ),
                verified_by=actor.id,
                verified_at=utc_now_naive(),
            )
        )

    now = utc_now_naive()
    for room in locked_rooms:
        room.operational_status = RoomOperationalStatus.OCCUPIED.value

    old_status = booking.booking_status
    booking.booking_status = BookingStatus.CHECKED_IN.value
    booking.checked_in_at = now

    get_or_create_folio_for_booking(db, booking)

    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=old_status,
            new_status=BookingStatus.CHECKED_IN.value,
            changed_by=actor.id,
            reason=payload.notes or "Guest checked in",
        )
    )
    record_audit_log(
        db,
        user_id=actor.id,
        action="booking.checked_in",
        entity_type="booking",
        entity_id=booking.id,
        before_data={"status": old_status},
        after_data={"status": BookingStatus.CHECKED_IN.value, "room_ids": room_ids},
    )
    db.commit()
    return get_booking_by_id(db, booking.id) or booking
