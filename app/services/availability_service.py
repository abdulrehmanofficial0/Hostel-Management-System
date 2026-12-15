from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import UNSELLABLE_ROOM_STATUSES
from app.models.room import Room
from app.models.room_type import RatePlan, RoomType
from app.repositories.booking_repository import find_overlapping_room_ids
from app.schemas.room import AvailableRoomOut, RoomOut
from app.services.hotel_service import get_or_create_default_hotel
from app.utils.date_time import validate_date_range
from app.utils.money import percent_of, round_money, to_decimal


def resolve_nightly_rate(
    db: Session,
    room: Room,
    check_in_date: date,
    rate_plan_id: Optional[int] = None,
) -> tuple[Decimal, Optional[int]]:
    """Resolve authoritative nightly price from RatePlan or RoomType base_price."""
    if rate_plan_id is not None:
        plan = db.scalar(
            select(RatePlan).where(
                RatePlan.id == rate_plan_id,
                RatePlan.room_type_id == room.room_type_id,
                RatePlan.hotel_id == room.hotel_id,
                RatePlan.is_active.is_(True),
            )
        )
        if plan and (
            (plan.valid_from is None or plan.valid_from <= check_in_date)
            and (plan.valid_to is None or plan.valid_to >= check_in_date)
        ):
            return to_decimal(plan.nightly_price), plan.id

    seasonal = db.scalar(
        select(RatePlan)
        .where(
            RatePlan.room_type_id == room.room_type_id,
            RatePlan.hotel_id == room.hotel_id,
            RatePlan.is_active.is_(True),
            or_(RatePlan.valid_from.is_(None), RatePlan.valid_from <= check_in_date),
            or_(RatePlan.valid_to.is_(None), RatePlan.valid_to >= check_in_date),
        )
        .order_by(RatePlan.id.desc())
    )
    if seasonal:
        return to_decimal(seasonal.nightly_price), seasonal.id
    return to_decimal(room.room_type.base_price), None


def room_capacity(room: Room) -> tuple[int, int, int]:
    """Return (max_adults, max_children, total_capacity) for a room."""
    max_adults = room.room_type.max_adults
    max_children = room.room_type.max_children
    total = room.capacity_override or (max_adults + max_children)
    return max_adults, max_children, total


def search_available_rooms(
    db: Session,
    *,
    hotel_id: int,
    check_in_date: date,
    check_out_date: date,
    adults: int = 1,
    children: int = 0,
    room_type_id: Optional[int] = None,
    max_price: Optional[Decimal] = None,
) -> list[AvailableRoomOut]:
    nights = validate_date_range(check_in_date, check_out_date)
    hotel = get_or_create_default_hotel(db, hotel_id)

    stmt = (
        select(Room)
        .join(RoomType, Room.room_type_id == RoomType.id)
        .options(
            selectinload(Room.room_type).selectinload(RoomType.amenities),
            selectinload(Room.room_type).selectinload(RoomType.images),
        )
        .where(
            Room.hotel_id == hotel_id,
            RoomType.is_active.is_(True),
            Room.operational_status.notin_(UNSELLABLE_ROOM_STATUSES),
        )
    )
    if room_type_id is not None:
        stmt = stmt.where(Room.room_type_id == room_type_id)

    candidate_rooms = list(db.scalars(stmt.order_by(Room.floor_number, Room.room_number)).all())
    if not candidate_rooms:
        return []

    booked_room_ids = find_overlapping_room_ids(
        db,
        room_ids=[room.id for room in candidate_rooms],
        check_in_date=check_in_date,
        check_out_date=check_out_date,
    )

    results: list[AvailableRoomOut] = []
    total_guests = adults + children
    for room in candidate_rooms:
        if room.id in booked_room_ids:
            continue

        max_adults, _, total_cap = room_capacity(room)
        if adults > max_adults and room.capacity_override is None:
            continue
        if total_guests > total_cap:
            continue

        nightly_rate, plan_id = resolve_nightly_rate(db, room, check_in_date)
        if max_price is not None and nightly_rate > to_decimal(max_price):
            continue

        subtotal = round_money(nightly_rate * nights)
        tax = percent_of(subtotal, to_decimal(hotel.tax_rate))
        total = round_money(subtotal + tax)

        results.append(
            AvailableRoomOut(
                room=RoomOut.model_validate(room),
                nightly_rate=nightly_rate,
                nights=nights,
                estimated_subtotal=subtotal,
                estimated_tax=tax,
                estimated_total=total,
                applied_rate_plan_id=plan_id,
            )
        )
    return results
