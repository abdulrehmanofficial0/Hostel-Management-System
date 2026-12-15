from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    BookingStatus,
    FolioItemType,
    MaintenanceRequestStatus,
    RoleName,
    RoomOperationalStatus,
)
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationDomainError
from app.models.booking import Booking, BookingRoom
from app.models.folio import FolioItem
from app.models.maintenance import MaintenanceLog, MaintenanceRequest
from app.models.role import Role
from app.models.room import Room
from app.models.user import User
from app.schemas.maintenance import (
    DamageBillingRequest,
    DamageReportOut,
    MaintenanceCompleteRequest,
    MaintenanceLogCreate,
    MaintenanceRequestCreate,
    MaintenanceRequestUpdate,
)
from app.services.audit_service import record_audit_log
from app.services.billing_service import add_folio_item, get_or_create_folio_for_booking
from app.services.notification_service import create_notification
from app.utils.date_time import utc_now_naive
from app.utils.money import ZERO, to_decimal


def list_maintenance_requests(
    db: Session,
    *,
    assigned_to: Optional[int] = None,
    status_filter: Optional[str] = None,
) -> list[MaintenanceRequest]:
    stmt = select(MaintenanceRequest).options(selectinload(MaintenanceRequest.logs))
    if assigned_to is not None:
        stmt = stmt.where(MaintenanceRequest.assigned_to == assigned_to)
    if status_filter:
        stmt = stmt.where(MaintenanceRequest.request_status == status_filter)
    return list(db.scalars(stmt.order_by(MaintenanceRequest.id.desc())).all())


def get_maintenance_request_or_404(db: Session, request_id: int) -> MaintenanceRequest:
    req = db.scalar(
        select(MaintenanceRequest)
        .options(selectinload(MaintenanceRequest.logs))
        .where(MaintenanceRequest.id == request_id)
    )
    if not req:
        raise NotFoundError("Maintenance request not found")
    return req


def create_maintenance_request(
    db: Session,
    payload: MaintenanceRequestCreate,
    actor: User,
) -> MaintenanceRequest:
    room = None
    if payload.room_id is not None:
        room = db.scalar(select(Room).where(Room.id == payload.room_id))
        if not room:
            raise NotFoundError("Room not found")

    req = MaintenanceRequest(
        room_id=payload.room_id,
        reported_by=actor.id,
        category=payload.category.strip(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        priority=payload.priority.value,
        request_status=MaintenanceRequestStatus.OPEN.value,
        marks_room_out_of_service=payload.marks_room_out_of_service,
        estimated_cost=to_decimal(payload.estimated_cost)
        if payload.estimated_cost is not None
        else None,
    )
    db.add(req)
    db.flush()

    if room and payload.marks_room_out_of_service:
        room.operational_status = RoomOperationalStatus.OUT_OF_SERVICE.value

    if req.category.lower() in {"guest_damage", "damage"} or (
        room is not None and req.estimated_cost is not None and req.estimated_cost > ZERO
    ):
        room_lbl = f"Room {room.room_number}" if room else "Hotel Area"
        est_lbl = f" (Est. ${req.estimated_cost})" if req.estimated_cost is not None else ""
        for role_name in (
            RoleName.SUPER_ADMIN.value,
            RoleName.HOTEL_MANAGER.value,
            RoleName.RECEPTIONIST.value,
        ):
            role_obj = db.scalar(select(Role).where(Role.name == role_name))
            if role_obj:
                for mgr_user in db.scalars(
                    select(User)
                    .join(User.roles)
                    .where(Role.id == role_obj.id, User.is_active.is_(True))
                ).all():
                    create_notification(
                        db,
                        user_id=mgr_user.id,
                        title="Room Damage / Guest Incident Reported",
                        message=f"{room_lbl}: {req.title}{est_lbl} reported by {actor.full_name}.",
                        metadata={
                            "request_id": req.id,
                            "room_id": req.room_id,
                            "category": req.category,
                        },
                    )

    record_audit_log(
        db,
        user_id=actor.id,
        action="maintenance.request_created",
        entity_type="maintenance_request",
        entity_id=req.id,
        after_data={
            "room_id": req.room_id,
            "priority": req.priority,
            "out_of_service": req.marks_room_out_of_service,
        },
    )
    db.commit()
    return get_maintenance_request_or_404(db, req.id)


def update_maintenance_request(
    db: Session,
    request_id: int,
    payload: MaintenanceRequestUpdate,
    actor: User,
) -> MaintenanceRequest:
    req = get_maintenance_request_or_404(db, request_id)
    elevated = (
        RoleName.SUPER_ADMIN.value in actor.role_names
        or "maintenance.assign" in actor.permission_codes
    )
    if not elevated and req.assigned_to is not None and req.assigned_to != actor.id:
        raise ForbiddenError("You can only update maintenance requests assigned to you")

    if payload.assigned_to is not None:
        req.assigned_to = payload.assigned_to
        if req.request_status == MaintenanceRequestStatus.OPEN.value:
            req.request_status = MaintenanceRequestStatus.ASSIGNED.value
        create_notification(
            db,
            user_id=payload.assigned_to,
            title="Maintenance Request Assigned",
            message=f"Maintenance request #{req.id}: {req.title}",
            metadata={"request_id": req.id, "room_id": req.room_id},
        )
    if payload.priority is not None:
        req.priority = payload.priority.value
    if payload.request_status is not None:
        req.request_status = payload.request_status.value
    if payload.estimated_cost is not None:
        req.estimated_cost = to_decimal(payload.estimated_cost)
    if payload.actual_cost is not None:
        req.actual_cost = to_decimal(payload.actual_cost)
    if payload.marks_room_out_of_service is not None:
        req.marks_room_out_of_service = payload.marks_room_out_of_service
        if req.room_id:
            room = db.scalar(select(Room).where(Room.id == req.room_id))
            if room and payload.marks_room_out_of_service:
                room.operational_status = RoomOperationalStatus.OUT_OF_SERVICE.value

    record_audit_log(
        db,
        user_id=actor.id,
        action="maintenance.request_updated",
        entity_type="maintenance_request",
        entity_id=req.id,
        after_data={"status": req.request_status, "assigned_to": req.assigned_to},
    )
    db.commit()
    return get_maintenance_request_or_404(db, req.id)


def add_maintenance_log(
    db: Session,
    request_id: int,
    payload: MaintenanceLogCreate,
    actor: User,
) -> MaintenanceLog:
    req = get_maintenance_request_or_404(db, request_id)
    elevated = (
        RoleName.SUPER_ADMIN.value in actor.role_names
        or "maintenance.assign" in actor.permission_codes
    )
    if not elevated and req.assigned_to is not None and req.assigned_to != actor.id:
        raise ForbiddenError("You can only log work on requests assigned to you")

    log = MaintenanceLog(
        request_id=req.id,
        user_id=actor.id,
        work_note=payload.work_note.strip(),
        parts_used=payload.parts_used,
    )
    db.add(log)
    if req.request_status in {
        MaintenanceRequestStatus.OPEN.value,
        MaintenanceRequestStatus.ASSIGNED.value,
    }:
        req.request_status = MaintenanceRequestStatus.IN_PROGRESS.value
    db.commit()
    db.refresh(log)
    return log


def complete_maintenance_request(
    db: Session,
    request_id: int,
    payload: MaintenanceCompleteRequest,
    actor: User,
) -> MaintenanceRequest:
    req = get_maintenance_request_or_404(db, request_id)
    req.request_status = MaintenanceRequestStatus.COMPLETED.value
    req.completed_at = utc_now_naive()
    if payload.actual_cost is not None:
        req.actual_cost = to_decimal(payload.actual_cost)
    if payload.work_note:
        db.add(
            MaintenanceLog(
                request_id=req.id,
                user_id=actor.id,
                work_note=payload.work_note.strip(),
            )
        )

    if req.room_id and payload.release_room_to_dirty:
        room = db.scalar(select(Room).where(Room.id == req.room_id))
        if room and room.operational_status in {
            RoomOperationalStatus.OUT_OF_SERVICE.value,
            RoomOperationalStatus.MAINTENANCE.value,
        }:
            # Release out-of-service room to 'dirty' so housekeeping inspects before selling
            room.operational_status = RoomOperationalStatus.DIRTY.value

    record_audit_log(
        db,
        user_id=actor.id,
        action="maintenance.request_completed",
        entity_type="maintenance_request",
        entity_id=req.id,
        after_data={"status": req.request_status, "actual_cost": str(req.actual_cost)},
    )
    db.commit()
    return get_maintenance_request_or_404(db, req.id)


def _find_latest_stay_booking_for_room(db: Session, room_id: int) -> Optional[Booking]:
    stmt = (
        select(Booking)
        .join(BookingRoom, BookingRoom.booking_id == Booking.id)
        .options(selectinload(Booking.guest))
        .where(
            BookingRoom.room_id == room_id,
            Booking.booking_status.in_(
                [
                    BookingStatus.CHECKED_IN.value,
                    BookingStatus.CHECKED_OUT.value,
                    BookingStatus.CONFIRMED.value,
                ]
            ),
        )
        .order_by(Booking.id.desc())
    )
    return db.scalar(stmt)


def list_damage_reports(db: Session) -> list[DamageReportOut]:
    rows = list(
        db.scalars(
            select(MaintenanceRequest)
            .options(selectinload(MaintenanceRequest.room), selectinload(MaintenanceRequest.reporter))
            .where(MaintenanceRequest.category.in_(["guest_damage", "damage"]))
            .order_by(MaintenanceRequest.id.desc())
        ).all()
    )
    out: list[DamageReportOut] = []
    for req in rows:
        src_ref = f"damage_request:{req.id}"
        billed_item = db.scalar(select(FolioItem).where(FolioItem.source_reference == src_ref))
        booking = _find_latest_stay_booking_for_room(db, req.room_id) if req.room_id else None
        out.append(
            DamageReportOut(
                id=req.id,
                room_id=req.room_id,
                room_number=req.room.room_number if req.room else None,
                reported_by=req.reported_by,
                reporter_name=req.reporter.full_name if req.reporter else f"User #{req.reported_by}",
                category=req.category,
                title=req.title,
                description=req.description,
                priority=req.priority,
                request_status=req.request_status,
                marks_room_out_of_service=req.marks_room_out_of_service,
                estimated_cost=req.estimated_cost,
                actual_cost=req.actual_cost,
                created_at=req.created_at,
                suggested_booking_id=booking.id if booking else None,
                suggested_booking_reference=booking.booking_reference if booking else None,
                suggested_guest_name=booking.guest.full_name if (booking and booking.guest) else None,
                already_billed=billed_item is not None,
                billed_folio_id=billed_item.folio_id if billed_item else None,
                billed_amount=billed_item.line_total if billed_item else None,
            )
        )
    return out


def bill_damage_to_guest_folio(
    db: Session,
    request_id: int,
    payload: DamageBillingRequest,
    actor: User,
) -> DamageReportOut:
    req = get_maintenance_request_or_404(db, request_id)
    src_ref = f"damage_request:{req.id}"
    if db.scalar(select(FolioItem).where(FolioItem.source_reference == src_ref)):
        raise ConflictError("This damage report has already been billed to a guest folio")

    booking: Optional[Booking] = None
    if payload.booking_id is not None:
        booking = db.scalar(
            select(Booking)
            .options(selectinload(Booking.guest))
            .where(Booking.id == payload.booking_id)
        )
    elif req.room_id is not None:
        booking = _find_latest_stay_booking_for_room(db, req.room_id)

    if not booking:
        raise ValidationDomainError(
            "No active or recent booking found for this room; provide booking_id explicitly"
        )

    folio = get_or_create_folio_for_booking(db, booking)
    amount = to_decimal(payload.amount)
    tax = to_decimal(payload.tax_amount)
    desc = (payload.description or f"Room Damage Charge: {req.title}").strip()

    add_folio_item(
        db,
        folio_id=folio.id,
        item_type=FolioItemType.FEE.value,
        description=desc,
        quantity=Decimal("1.00"),
        unit_price=amount,
        tax_amount=tax,
        source_reference=src_ref,
        actor_id=actor.id,
        allow_reopen=True,
        commit=False,
    )
    req.actual_cost = amount
    db.add(
        MaintenanceLog(
            request_id=req.id,
            user_id=actor.id,
            work_note=f"Billed {amount} (+ tax {tax}) to Booking {booking.booking_reference} (Folio #{folio.id})",
        )
    )
    if booking.guest and booking.guest.user_id:
        create_notification(
            db,
            user_id=booking.guest.user_id,
            title="Damage Charge Added to Folio",
            message=f"{desc} ({amount}) was posted to booking {booking.booking_reference}.",
            metadata={"booking_id": booking.id, "folio_id": folio.id, "request_id": req.id},
        )
    record_audit_log(
        db,
        user_id=actor.id,
        action="damage.billed_to_guest",
        entity_type="maintenance_request",
        entity_id=req.id,
        after_data={
            "booking_id": booking.id,
            "folio_id": folio.id,
            "amount": str(amount),
        },
    )
    db.commit()
    return next(d for d in list_damage_reports(db) if d.id == req.id)
