from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import RoleName
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.booking_repository import get_booking_by_id
from app.schemas.booking import (
    AssignRoomRequest,
    BookingOut,
    WalkInBookingCreateRequest,
)
from app.schemas.checkin_checkout import (
    CheckInRequest,
    CheckOutRequest,
    FolioChargeCreate,
)
from app.schemas.guest import GuestStaffOut
from app.schemas.invoice import FolioItemOut, InvoiceOut
from app.schemas.maintenance import DamageBillingRequest, DamageReportOut
from app.services import (
    billing_service,
    booking_service,
    checkin_service,
    checkout_service,
    guest_service,
    maintenance_service,
    report_service,
)


router = APIRouter(
    dependencies=[
        Depends(
            require_roles(
                RoleName.RECEPTIONIST.value,
                RoleName.HOTEL_MANAGER.value,
                RoleName.SUPER_ADMIN.value,
            )
        )
    ]
)


@router.get("/dashboard")
def receptionist_dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("booking.view")),
) -> dict:
    ops = report_service.get_operational_summary(db)
    recent = booking_service.list_hotel_bookings(db, limit=15)
    return {
        "summary": ops.model_dump(),
        "recent_bookings": [BookingOut.model_validate(b).model_dump() for b in recent],
    }


@router.post("/walk-in-bookings", response_model=BookingOut, status_code=201)
def create_walk_in_booking(
    payload: WalkInBookingCreateRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.walkin")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.create_walkin_booking(db, payload, actor)
    )


@router.get("/guests/search", response_model=List[GuestStaffOut])
def search_guests(
    q: str = Query(default="", max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("guest.view")),
) -> List[GuestStaffOut]:
    return [GuestStaffOut.model_validate(g) for g in guest_service.find_guests(db, q)]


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


@router.post("/bookings/{booking_id}/assign-room", response_model=BookingOut)
def assign_room(
    booking_id: int,
    payload: AssignRoomRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("booking.modify")),
) -> BookingOut:
    return BookingOut.model_validate(
        booking_service.assign_room_to_booking(db, booking_id, payload, actor)
    )


@router.post("/bookings/{booking_id}/charges", response_model=FolioItemOut, status_code=201)
def add_charge_to_booking_folio(
    booking_id: int,
    payload: FolioChargeCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("folio.charge.add")),
) -> FolioItemOut:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    folio = billing_service.get_or_create_folio_for_booking(db, booking)
    item = billing_service.add_folio_item(
        db,
        folio_id=folio.id,
        item_type=payload.item_type.value,
        description=payload.description,
        quantity=payload.quantity,
        unit_price=payload.unit_price,
        tax_amount=payload.tax_amount,
        source_reference=payload.source_reference,
        actor_id=actor.id,
    )
    return FolioItemOut.model_validate(item)


@router.get("/bills")
def list_guest_bills(
    q: str = Query(default="", max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("folio.view")),
) -> List[dict]:
    return billing_service.list_bills_for_receptionist(db, query=q)


@router.post("/bookings/{booking_id}/invoice", response_model=InvoiceOut, status_code=201)
def generate_booking_invoice(
    booking_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("folio.charge.add")),
) -> InvoiceOut:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    folio = billing_service.get_or_create_folio_for_booking(db, booking)
    inv = billing_service.issue_invoice_for_folio(db, folio.id, actor_id=actor.id)
    return InvoiceOut.model_validate(inv)


@router.get("/damage-reports", response_model=List[DamageReportOut])
def get_receptionist_damage_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("folio.view")),
) -> List[DamageReportOut]:
    return maintenance_service.list_damage_reports(db)


@router.post("/damage-reports/{request_id}/bill-guest", response_model=DamageReportOut)
def receptionist_bill_damage_to_guest(
    request_id: int,
    payload: DamageBillingRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("folio.charge.add")),
) -> DamageReportOut:
    return maintenance_service.bill_damage_to_guest_folio(db, request_id, payload, actor)
