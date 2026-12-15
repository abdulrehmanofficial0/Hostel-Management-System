from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import (
    BookingSource,
    BookingStatus,
    NotificationChannel,
    RoleName,
    UNSELLABLE_ROOM_STATUSES,
)
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationDomainError,
)
from app.models.booking import (
    Booking,
    BookingCancellation,
    BookingGuest,
    BookingRoom,
    BookingStatusHistory,
    CancellationPolicy,
)
from app.models.guest import Guest
from app.models.payment import Payment
from app.models.room import Room
from app.models.user import User
from app.repositories.booking_repository import (
    find_overlapping_room_ids,
    get_booking_by_id,
)
from app.repositories.room_repository import lock_rooms_for_update
from app.schemas.booking import (
    AssignRoomRequest,
    BookingCancelRequest,
    BookingCreateRequest,
    BookingModifyRequest,
    WalkInBookingCreateRequest,
)
from app.services.audit_service import record_audit_log
from app.services.availability_service import resolve_nightly_rate, room_capacity
from app.services.guest_service import get_guest_or_404, get_or_create_guest_for_user
from app.services.hotel_service import get_or_create_default_hotel
from app.services.notification_service import create_notification, dispatch_email_best_effort
from app.utils.date_time import utc_now_naive, validate_date_range
from app.utils.money import ZERO, percent_of, round_money, to_decimal
from app.utils.reference_generator import generate_booking_reference
from app.utils.validators import validate_phone


def _assert_booking_access(booking: Booking, actor: User, require_staff: bool = False) -> None:
    staff_roles = {
        RoleName.SUPER_ADMIN.value,
        RoleName.HOTEL_MANAGER.value,
        RoleName.RECEPTIONIST.value,
        RoleName.ACCOUNTANT.value,
        RoleName.RESTAURANT.value,
    }
    if set(actor.role_names) & staff_roles:
        return
    if require_staff:
        raise ForbiddenError("Staff permission required for this operation")
    if booking.guest and booking.guest.user_id == actor.id:
        return
    raise ForbiddenError("You are not authorized to access this booking")


def _validate_and_price_rooms(
    db: Session,
    *,
    hotel_id: int,
    room_inputs,
    locked_rooms_by_id: dict[int, Room],
    check_in_date: date,
    check_out_date: date,
    nights: int,
    exclude_booking_id: Optional[int] = None,
) -> tuple[list[tuple[Room, int, int, Optional[int], Decimal, Decimal]], Decimal]:
    if len(locked_rooms_by_id) != len({r.room_id for r in room_inputs}):
        raise NotFoundError("One or more requested rooms were not found")

    overlapping = find_overlapping_room_ids(
        db,
        room_ids=list(locked_rooms_by_id.keys()),
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        exclude_booking_id=exclude_booking_id,
    )
    if overlapping:
        nums = ", ".join(locked_rooms_by_id[rid].room_number for rid in sorted(overlapping))
        raise ConflictError(f"Room(s) already reserved for selected dates: {nums}")

    priced_items: list[tuple[Room, int, int, Optional[int], Decimal, Decimal]] = []
    subtotal = ZERO
    for item in room_inputs:
        room = locked_rooms_by_id[item.room_id]
        if room.hotel_id != hotel_id:
            raise ValidationDomainError(f"Room {room.room_number} does not belong to this hotel")
        if not room.room_type or not room.room_type.is_active:
            raise ValidationDomainError(f"Room {room.room_number} belongs to an inactive room type")
        if room.operational_status in UNSELLABLE_ROOM_STATUSES:
            raise ConflictError(
                f"Room {room.room_number} is currently {room.operational_status} and cannot be booked"
            )

        max_adults, _, total_cap = room_capacity(room)
        if item.adults > max_adults and room.capacity_override is None:
            raise ValidationDomainError(
                f"Room {room.room_number} allows at most {max_adults} adults"
            )
        if item.adults + item.children > total_cap:
            raise ValidationDomainError(
                f"Room {room.room_number} maximum capacity is {total_cap} guests"
            )

        nightly_rate, resolved_plan_id = resolve_nightly_rate(
            db, room, check_in_date, item.rate_plan_id
        )
        line_total = round_money(nightly_rate * nights)
        subtotal = round_money(subtotal + line_total)
        priced_items.append(
            (room, item.adults, item.children, resolved_plan_id, nightly_rate, line_total)
        )

    return priced_items, subtotal


def _create_booking_core(
    db: Session,
    *,
    hotel_id: int,
    guest: Guest,
    actor: User,
    check_in_date: date,
    check_out_date: date,
    adults: int,
    children: int,
    room_inputs,
    special_requests: Optional[str],
    discount_amount: Decimal,
    source: str,
    initial_status: str,
) -> Booking:
    nights = validate_date_range(check_in_date, check_out_date)
    hotel = get_or_create_default_hotel(db, hotel_id)

    requested_room_ids = [r.room_id for r in room_inputs]
    if len(requested_room_ids) != len(set(requested_room_ids)):
        raise ValidationDomainError("Duplicate room IDs in a single reservation request")

    # Lock parent Room rows in deterministic order to eliminate phantom/gap double-booking races
    locked_rooms = lock_rooms_for_update(db, requested_room_ids)
    locked_by_id = {room.id: room for room in locked_rooms}

    priced_items, subtotal = _validate_and_price_rooms(
        db,
        hotel_id=hotel.id,
        room_inputs=room_inputs,
        locked_rooms_by_id=locked_by_id,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        nights=nights,
    )

    discount = to_decimal(discount_amount)
    if discount > subtotal:
        raise ValidationDomainError("Discount cannot exceed booking subtotal")
    taxable = round_money(subtotal - discount)
    tax_total = percent_of(taxable, to_decimal(hotel.tax_rate))
    grand_total = round_money(taxable + tax_total)

    booking = Booking(
        hotel_id=hotel.id,
        booking_reference=generate_booking_reference(),
        guest_id=guest.id,
        created_by=actor.id,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        adults=adults,
        children=children,
        booking_status=initial_status,
        source=source,
        special_requests=special_requests,
        subtotal=subtotal,
        tax_total=tax_total,
        discount_total=discount,
        grand_total=grand_total,
    )
    db.add(booking)
    db.flush()

    for room, r_adults, r_children, plan_id, nightly_rate, line_total in priced_items:
        db.add(
            BookingRoom(
                booking_id=booking.id,
                room_id=room.id,
                rate_plan_id=plan_id,
                adults=r_adults,
                children=r_children,
                nightly_rate=nightly_rate,
                line_total=line_total,
            )
        )

    db.add(BookingGuest(booking_id=booking.id, guest_id=guest.id, is_primary=True))
    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=None,
            new_status=initial_status,
            changed_by=actor.id,
            reason=f"Booking created via {source}",
        )
    )
    record_audit_log(
        db,
        user_id=actor.id,
        action="booking.created",
        entity_type="booking",
        entity_id=booking.id,
        after_data={
            "booking_reference": booking.booking_reference,
            "status": initial_status,
            "grand_total": str(grand_total),
        },
    )

    if guest.user_id:
        create_notification(
            db,
            user_id=guest.user_id,
            title="Reservation Received",
            message=(
                f"Booking {booking.booking_reference} ({check_in_date} to {check_out_date}) "
                f"is {initial_status}."
            ),
            channel=NotificationChannel.IN_APP.value,
            metadata={
                "booking_id": booking.id,
                "booking_reference": booking.booking_reference,
                "action_url": f"/customer/bookings/{booking.id}",
            },
        )

    db.commit()

    # Best-effort email after commit so notification failure never rolls back booking
    dispatch_email_best_effort(
        recipient_email=guest.email,
        subject=f"HotelX Pro Reservation {booking.booking_reference}",
        body=f"Your reservation {booking.booking_reference} for {check_in_date} to {check_out_date} is {initial_status}.",
    )

    return get_booking_by_id(db, booking.id) or booking


def create_customer_booking(
    db: Session,
    payload: BookingCreateRequest,
    actor: User,
) -> Booking:
    guest = get_or_create_guest_for_user(db, actor)
    hotel = get_or_create_default_hotel(db, payload.hotel_id)
    auto_confirm = bool((hotel.settings or {}).get("auto_confirm_online_bookings", True))
    initial_status = (
        BookingStatus.CONFIRMED.value if auto_confirm else BookingStatus.PENDING.value
    )
    # Customers cannot apply arbitrary manual discounts on online self-booking
    return _create_booking_core(
        db,
        hotel_id=payload.hotel_id,
        guest=guest,
        actor=actor,
        check_in_date=payload.check_in_date,
        check_out_date=payload.check_out_date,
        adults=payload.adults,
        children=payload.children,
        room_inputs=payload.rooms,
        special_requests=payload.special_requests,
        discount_amount=ZERO,
        source=BookingSource.ONLINE.value,
        initial_status=initial_status,
    )


def create_walkin_booking(
    db: Session,
    payload: WalkInBookingCreateRequest,
    actor: User,
) -> Booking:
    g_in = payload.guest
    if g_in.guest_id is not None:
        guest = get_guest_or_404(db, g_in.guest_id)
    else:
        if not g_in.first_name or not g_in.last_name or not g_in.phone:
            raise ValidationDomainError(
                "Walk-in booking requires existing guest_id or first_name, last_name, and phone"
            )
        guest = Guest(
            first_name=g_in.first_name.strip(),
            last_name=g_in.last_name.strip(),
            email=g_in.email.strip().lower() if g_in.email else None,
            phone=validate_phone(g_in.phone) or g_in.phone,
            address=g_in.address,
        )
        db.add(guest)
        db.flush()

    initial_status = (
        BookingStatus.CONFIRMED.value
        if payload.confirm_immediately
        else BookingStatus.PENDING.value
    )
    return _create_booking_core(
        db,
        hotel_id=payload.hotel_id,
        guest=guest,
        actor=actor,
        check_in_date=payload.check_in_date,
        check_out_date=payload.check_out_date,
        adults=payload.adults,
        children=payload.children,
        room_inputs=payload.rooms,
        special_requests=payload.special_requests,
        discount_amount=payload.discount_amount,
        source=BookingSource.WALK_IN.value,
        initial_status=initial_status,
    )


def get_booking_for_actor(db: Session, booking_id: int, actor: User) -> Booking:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    _assert_booking_access(booking, actor)
    return booking


def list_bookings_for_customer(db: Session, actor: User) -> list[Booking]:
    guest = get_or_create_guest_for_user(db, actor)
    db.commit()
    stmt = (
        select(Booking)
        .where(Booking.guest_id == guest.id)
        .order_by(Booking.id.desc())
    )
    return list(db.scalars(stmt).all())


def list_hotel_bookings(
    db: Session,
    *,
    hotel_id: int = 1,
    status_filter: Optional[str] = None,
    limit: int = 100,
) -> list[Booking]:
    stmt = select(Booking).where(Booking.hotel_id == hotel_id)
    if status_filter:
        stmt = stmt.where(Booking.booking_status == status_filter)
    return list(db.scalars(stmt.order_by(Booking.id.desc()).limit(limit)).all())


def modify_booking(
    db: Session,
    booking_id: int,
    payload: BookingModifyRequest,
    actor: User,
) -> Booking:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    _assert_booking_access(booking, actor, require_staff=True)

    if booking.booking_status in {
        BookingStatus.CHECKED_OUT.value,
        BookingStatus.CANCELLED.value,
        BookingStatus.REJECTED.value,
    }:
        raise ConflictError(f"Cannot modify a {booking.booking_status} booking")

    old_status = booking.booking_status
    new_in = payload.check_in_date or booking.check_in_date
    new_out = payload.check_out_date or booking.check_out_date
    nights = validate_date_range(new_in, new_out)

    if payload.check_in_date is not None or payload.check_out_date is not None:
        room_ids = [br.room_id for br in booking.booking_rooms]
        lock_rooms_for_update(db, room_ids)
        overlapping = find_overlapping_room_ids(
            db,
            room_ids=room_ids,
            check_in_date=new_in,
            check_out_date=new_out,
            exclude_booking_id=booking.id,
        )
        if overlapping:
            raise ConflictError("Selected rooms are unavailable for the modified dates")

        hotel = get_or_create_default_hotel(db, booking.hotel_id)
        subtotal = ZERO
        for br in booking.booking_rooms:
            br.line_total = round_money(to_decimal(br.nightly_rate) * nights)
            subtotal = round_money(subtotal + br.line_total)
        booking.check_in_date = new_in
        booking.check_out_date = new_out
        booking.subtotal = subtotal
        taxable = max(ZERO, round_money(subtotal - to_decimal(booking.discount_total)))
        booking.tax_total = percent_of(taxable, to_decimal(hotel.tax_rate))
        booking.grand_total = round_money(taxable + booking.tax_total)

    if payload.adults is not None:
        booking.adults = payload.adults
    if payload.children is not None:
        booking.children = payload.children
    if payload.special_requests is not None:
        booking.special_requests = payload.special_requests
    if payload.booking_status is not None and payload.booking_status != old_status:
        allowed_manual = {
            BookingStatus.PENDING.value,
            BookingStatus.CONFIRMED.value,
            BookingStatus.NO_SHOW.value,
            BookingStatus.REJECTED.value,
        }
        if payload.booking_status not in allowed_manual:
            raise ValidationDomainError(
                "Use dedicated check-in, check-out, or cancellation endpoints for stay transitions"
            )
        booking.booking_status = payload.booking_status
        db.add(
            BookingStatusHistory(
                booking_id=booking.id,
                old_status=old_status,
                new_status=payload.booking_status,
                changed_by=actor.id,
                reason="Status updated by staff",
            )
        )

    record_audit_log(
        db,
        user_id=actor.id,
        action="booking.modified",
        entity_type="booking",
        entity_id=booking.id,
        before_data={"status": old_status},
        after_data={"status": booking.booking_status, "grand_total": str(booking.grand_total)},
    )
    db.commit()
    return get_booking_by_id(db, booking.id) or booking


def assign_room_to_booking(
    db: Session,
    booking_id: int,
    payload: AssignRoomRequest,
    actor: User,
) -> Booking:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    _assert_booking_access(booking, actor, require_staff=True)

    if booking.booking_status not in {
        BookingStatus.PENDING.value,
        BookingStatus.CONFIRMED.value,
    }:
        raise ConflictError("Rooms can only be reassigned before check-in")

    target_br = next((br for br in booking.booking_rooms if br.room_id == payload.old_room_id), None)
    if not target_br:
        raise NotFoundError("Old room assignment not found on this booking")

    locked = lock_rooms_for_update(db, [payload.old_room_id, payload.new_room_id])
    by_id = {r.id: r for r in locked}
    new_room = by_id.get(payload.new_room_id)
    if not new_room:
        raise NotFoundError("New room not found")
    if new_room.hotel_id != booking.hotel_id:
        raise ValidationDomainError("New room belongs to a different hotel")
    if new_room.operational_status in UNSELLABLE_ROOM_STATUSES:
        raise ConflictError(f"Room {new_room.room_number} is {new_room.operational_status}")

    overlapping = find_overlapping_room_ids(
        db,
        room_ids=[new_room.id],
        check_in_date=booking.check_in_date,
        check_out_date=booking.check_out_date,
        exclude_booking_id=booking.id,
    )
    if overlapping:
        raise ConflictError(f"Room {new_room.room_number} is already reserved for these dates")

    nights = validate_date_range(booking.check_in_date, booking.check_out_date)
    nightly_rate, plan_id = resolve_nightly_rate(db, new_room, booking.check_in_date)
    target_br.room_id = new_room.id
    target_br.rate_plan_id = plan_id
    target_br.nightly_rate = nightly_rate
    target_br.line_total = round_money(nightly_rate * nights)

    hotel = get_or_create_default_hotel(db, booking.hotel_id)
    subtotal = sum((to_decimal(br.line_total) for br in booking.booking_rooms), ZERO)
    booking.subtotal = round_money(subtotal)
    taxable = max(ZERO, round_money(booking.subtotal - to_decimal(booking.discount_total)))
    booking.tax_total = percent_of(taxable, to_decimal(hotel.tax_rate))
    booking.grand_total = round_money(taxable + booking.tax_total)

    record_audit_log(
        db,
        user_id=actor.id,
        action="booking.room_reassigned",
        entity_type="booking",
        entity_id=booking.id,
        before_data={"room_id": payload.old_room_id},
        after_data={"room_id": payload.new_room_id},
    )
    db.commit()
    return get_booking_by_id(db, booking.id) or booking


def cancel_booking(
    db: Session,
    booking_id: int,
    payload: BookingCancelRequest,
    actor: User,
) -> Booking:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    _assert_booking_access(booking, actor)

    if booking.booking_status not in {
        BookingStatus.PENDING.value,
        BookingStatus.CONFIRMED.value,
    }:
        raise ConflictError(f"Cannot cancel a booking in status '{booking.booking_status}'")

    policy = db.scalar(
        select(CancellationPolicy)
        .where(
            CancellationPolicy.hotel_id == booking.hotel_id,
            CancellationPolicy.is_active.is_(True),
        )
        .order_by(CancellationPolicy.id.desc())
    )

    fee = ZERO
    now = utc_now_naive()
    hours_until_checkin = (
        datetime.combine(booking.check_in_date, datetime.min.time()) - now
    ).total_seconds() / 3600.0
    if policy and isinstance(policy.policy_rules, dict):
        free_hours = float(policy.policy_rules.get("free_cancel_hours_before_checkin", 24))
        fee_percent = to_decimal(policy.policy_rules.get("late_fee_percent", "20.00"))
        if hours_until_checkin < free_hours:
            fee = percent_of(to_decimal(booking.grand_total), fee_percent)

    paid_total = ZERO
    if booking.folio:
        payments = list(
            db.scalars(select(Payment).where(Payment.folio_id == booking.folio.id)).all()
        )
        paid_total = sum((to_decimal(p.amount) for p in payments), ZERO)
    refund_due = max(ZERO, round_money(paid_total - fee))

    old_status = booking.booking_status
    booking.booking_status = BookingStatus.CANCELLED.value
    db.add(
        BookingCancellation(
            booking_id=booking.id,
            cancelled_by=actor.id,
            reason=payload.reason,
            cancellation_fee=fee,
            refund_due=refund_due,
        )
    )
    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=old_status,
            new_status=BookingStatus.CANCELLED.value,
            changed_by=actor.id,
            reason=payload.reason or "Cancelled",
        )
    )
    record_audit_log(
        db,
        user_id=actor.id,
        action="booking.cancelled",
        entity_type="booking",
        entity_id=booking.id,
        before_data={"status": old_status},
        after_data={
            "status": BookingStatus.CANCELLED.value,
            "cancellation_fee": str(fee),
            "refund_due": str(refund_due),
        },
    )
    if booking.guest and booking.guest.user_id:
        create_notification(
            db,
            user_id=booking.guest.user_id,
            title="Reservation Cancelled",
            message=f"Booking {booking.booking_reference} has been cancelled.",
            metadata={"booking_id": booking.id, "booking_reference": booking.booking_reference},
        )
    db.commit()
    return get_booking_by_id(db, booking.id) or booking
