from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import INVENTORY_BLOCKING_BOOKING_STATUSES
from app.models.booking import Booking, BookingRoom


def get_booking_by_id(db: Session, booking_id: int) -> Optional[Booking]:
    stmt = (
        select(Booking)
        .options(
            selectinload(Booking.guest),
            selectinload(Booking.booking_rooms).selectinload(BookingRoom.room),
            selectinload(Booking.status_history),
        )
        .where(Booking.id == booking_id)
    )
    return db.scalar(stmt)


def get_booking_by_reference(db: Session, booking_reference: str) -> Optional[Booking]:
    stmt = (
        select(Booking)
        .options(
            selectinload(Booking.guest),
            selectinload(Booking.booking_rooms).selectinload(BookingRoom.room),
        )
        .where(Booking.booking_reference == booking_reference)
    )
    return db.scalar(stmt)


def find_overlapping_room_ids(
    db: Session,
    room_ids: list[int],
    check_in_date: date,
    check_out_date: date,
    exclude_booking_id: Optional[int] = None,
) -> set[int]:
    """Return room IDs with active bookings overlapping half-open [check_in, check_out)."""
    if not room_ids:
        return set()
    stmt = (
        select(BookingRoom.room_id)
        .join(Booking, Booking.id == BookingRoom.booking_id)
        .where(
            BookingRoom.room_id.in_(room_ids),
            Booking.booking_status.in_(INVENTORY_BLOCKING_BOOKING_STATUSES),
            Booking.check_in_date < check_out_date,
            Booking.check_out_date > check_in_date,
        )
    )
    if exclude_booking_id is not None:
        stmt = stmt.where(Booking.id != exclude_booking_id)
    return set(db.scalars(stmt).all())
