from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    FolioItemType,
    FolioStatus,
    InvoiceStatus,
    PaymentStatus,
    RoleName,
)
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.booking import Booking
from app.models.folio import FolioItem, GuestFolio
from app.models.invoice import Invoice
from app.models.payment import Payment, Refund
from app.models.user import User
from app.services.audit_service import record_audit_log
from app.services.hotel_service import get_or_create_default_hotel
from app.utils.date_time import utc_now_naive
from app.utils.money import ZERO, round_money, to_decimal
from app.utils.reference_generator import generate_invoice_number


def get_or_create_folio_for_booking(db: Session, booking: Booking) -> GuestFolio:
    folio = db.scalar(
        select(GuestFolio)
        .options(selectinload(GuestFolio.items))
        .where(GuestFolio.booking_id == booking.id)
    )
    if folio:
        return folio

    folio = GuestFolio(
        booking_id=booking.id,
        guest_id=booking.guest_id,
        folio_status=FolioStatus.OPEN.value,
        balance=ZERO,
    )
    db.add(folio)
    db.flush()

    # Seed room night charges from booking_rooms
    for br in booking.booking_rooms:
        room_num = br.room.room_number if br.room else f"Room#{br.room_id}"
        item = FolioItem(
            folio_id=folio.id,
            item_type=FolioItemType.ROOM_CHARGE.value,
            description=f"Room {room_num} ({booking.check_in_date} to {booking.check_out_date})",
            quantity=Decimal("1.00"),
            unit_price=to_decimal(br.line_total),
            tax_amount=ZERO,
            line_total=to_decimal(br.line_total),
            source_reference=f"booking_room:{br.id}",
        )
        db.add(item)

    if to_decimal(booking.tax_total) > ZERO:
        db.add(
            FolioItem(
                folio_id=folio.id,
                item_type=FolioItemType.TAX.value,
                description="Room occupancy tax",
                quantity=Decimal("1.00"),
                unit_price=to_decimal(booking.tax_total),
                tax_amount=ZERO,
                line_total=to_decimal(booking.tax_total),
                source_reference=f"booking:{booking.id}",
            )
        )

    if to_decimal(booking.discount_total) > ZERO:
        discount_val = -to_decimal(booking.discount_total)
        db.add(
            FolioItem(
                folio_id=folio.id,
                item_type=FolioItemType.DISCOUNT.value,
                description="Booking discount",
                quantity=Decimal("1.00"),
                unit_price=discount_val,
                tax_amount=ZERO,
                line_total=discount_val,
                source_reference=f"booking:{booking.id}",
            )
        )

    db.flush()
    recalculate_folio_balance(db, folio.id)
    return folio


def recalculate_folio_balance(db: Session, folio_id: int) -> Decimal:
    folio = db.scalar(select(GuestFolio).where(GuestFolio.id == folio_id))
    if not folio:
        raise NotFoundError("Guest folio not found")

    items = list(db.scalars(select(FolioItem).where(FolioItem.folio_id == folio.id)).all())
    payments = list(db.scalars(select(Payment).where(Payment.folio_id == folio.id)).all())

    charges_total = sum((to_decimal(i.line_total) for i in items), ZERO)
    paid_total = sum(
        (
            to_decimal(p.amount)
            for p in payments
            if p.payment_status
            in {
                PaymentStatus.PAID.value,
                PaymentStatus.PARTIALLY_PAID.value,
                PaymentStatus.PARTIALLY_REFUNDED.value,
            }
        ),
        ZERO,
    )
    refunds = list(
        db.scalars(
            select(Refund)
            .join(Payment, Payment.id == Refund.payment_id)
            .where(
                Payment.folio_id == folio.id,
                Refund.refund_status.in_(["approved", "processed"]),
            )
        ).all()
    )
    refunded_total = sum((to_decimal(r.amount) for r in refunds), ZERO)
    net_paid = round_money(paid_total - refunded_total)
    folio.balance = round_money(charges_total - net_paid)
    db.flush()
    return folio.balance


def add_folio_item(
    db: Session,
    *,
    folio_id: int,
    item_type: str,
    description: str,
    quantity: Decimal,
    unit_price: Decimal,
    tax_amount: Decimal = ZERO,
    source_reference: Optional[str] = None,
    actor_id: Optional[int] = None,
    allow_reopen: bool = False,
    commit: bool = True,
) -> FolioItem:
    folio = db.scalar(select(GuestFolio).where(GuestFolio.id == folio_id))
    if not folio:
        raise NotFoundError("Guest folio not found")
    if folio.folio_status == FolioStatus.CLOSED.value:
        if not allow_reopen:
            raise ConflictError("Cannot add charges to a closed folio")
        folio.folio_status = FolioStatus.OPEN.value
        folio.closed_at = None
    elif folio.folio_status == FolioStatus.SETTLED.value and allow_reopen:
        folio.folio_status = FolioStatus.OPEN.value

    qty = to_decimal(quantity)
    price = to_decimal(unit_price)
    tax = to_decimal(tax_amount)
    line_total = round_money((qty * price) + tax)
    if item_type == FolioItemType.DISCOUNT.value and line_total > ZERO:
        line_total = -line_total

    item = FolioItem(
        folio_id=folio.id,
        item_type=item_type,
        description=description.strip(),
        quantity=qty,
        unit_price=price,
        tax_amount=tax,
        line_total=line_total,
        source_reference=source_reference,
    )
    db.add(item)
    db.flush()
    recalculate_folio_balance(db, folio.id)

    record_audit_log(
        db,
        user_id=actor_id,
        action="folio.item_added",
        entity_type="folio",
        entity_id=folio.id,
        after_data={
            "item_type": item_type,
            "description": item.description,
            "line_total": str(line_total),
        },
    )
    if commit:
        db.commit()
        db.refresh(item)
    return item


def issue_invoice_for_folio(
    db: Session,
    folio_id: int,
    actor_id: Optional[int] = None,
    commit: bool = True,
) -> Invoice:
    folio = db.scalar(
        select(GuestFolio)
        .options(selectinload(GuestFolio.booking))
        .where(GuestFolio.id == folio_id)
    )
    if not folio:
        raise NotFoundError("Guest folio not found")

    recalculate_folio_balance(db, folio.id)
    folio_items = list(
        db.scalars(
            select(FolioItem).where(FolioItem.folio_id == folio.id).order_by(FolioItem.id)
        ).all()
    )

    subtotal = ZERO
    tax_total = ZERO
    discount_total = ZERO
    snapshot_items = []
    for item in folio_items:
        lt = to_decimal(item.line_total)
        if item.item_type == FolioItemType.DISCOUNT.value or lt < ZERO:
            discount_total = round_money(discount_total + abs(lt))
        elif item.item_type == FolioItemType.TAX.value:
            tax_total = round_money(tax_total + lt)
        else:
            subtotal = round_money(subtotal + round_money(to_decimal(item.quantity) * to_decimal(item.unit_price)))
            tax_total = round_money(tax_total + to_decimal(item.tax_amount))

        snapshot_items.append(
            {
                "item_type": item.item_type,
                "description": item.description,
                "quantity": str(item.quantity),
                "unit_price": str(item.unit_price),
                "tax_amount": str(item.tax_amount),
                "line_total": str(item.line_total),
            }
        )

    total_amount = max(ZERO, round_money(subtotal + tax_total - discount_total))
    inv_status = (
        InvoiceStatus.PAID.value
        if to_decimal(folio.balance) <= ZERO
        else (
            InvoiceStatus.PARTIALLY_PAID.value
            if to_decimal(folio.balance) < total_amount
            else InvoiceStatus.ISSUED.value
        )
    )

    hotel = get_or_create_default_hotel(db, folio.booking.hotel_id if folio.booking else 1)
    invoice = Invoice(
        invoice_number=generate_invoice_number(),
        folio_id=folio.id,
        issued_at=utc_now_naive(),
        subtotal=subtotal,
        tax_total=tax_total,
        discount_total=discount_total,
        total_amount=total_amount,
        invoice_status=inv_status,
        snapshot={
            "hotel_name": hotel.name,
            "currency_code": hotel.currency_code,
            "booking_reference": folio.booking.booking_reference if folio.booking else None,
            "items": snapshot_items,
            "outstanding_balance": str(folio.balance),
        },
    )
    db.add(invoice)
    db.flush()

    record_audit_log(
        db,
        user_id=actor_id,
        action="invoice.issued",
        entity_type="invoice",
        entity_id=invoice.id,
        after_data={"invoice_number": invoice.invoice_number, "total": str(total_amount)},
    )
    if commit:
        db.commit()
        db.refresh(invoice)
    return invoice


def get_invoice_for_actor(db: Session, invoice_id: int, actor: User) -> Invoice:
    invoice = db.scalar(
        select(Invoice)
        .options(
            selectinload(Invoice.folio).selectinload(GuestFolio.guest),
            selectinload(Invoice.folio).selectinload(GuestFolio.booking),
        )
        .where(Invoice.id == invoice_id)
    )
    if not invoice:
        raise NotFoundError("Invoice not found")

    staff_roles = {
        RoleName.SUPER_ADMIN.value,
        RoleName.HOTEL_MANAGER.value,
        RoleName.RECEPTIONIST.value,
        RoleName.ACCOUNTANT.value,
    }
    if not (set(actor.role_names) & staff_roles):
        if not invoice.folio or not invoice.folio.guest or invoice.folio.guest.user_id != actor.id:
            raise ForbiddenError("Not authorized to view this invoice")
    return invoice


def list_invoices_for_customer(db: Session, actor: User) -> list[Invoice]:
    stmt = (
        select(Invoice)
        .join(GuestFolio, GuestFolio.id == Invoice.folio_id)
        .where(GuestFolio.guest.has(user_id=actor.id))
        .order_by(Invoice.id.desc())
    )
    return list(db.scalars(stmt).all())


def build_booking_bill_summary(db: Session, booking: Booking) -> dict:
    folio = get_or_create_folio_for_booking(db, booking)
    items = list(
        db.scalars(select(FolioItem).where(FolioItem.folio_id == folio.id).order_by(FolioItem.id)).all()
    )
    payments = list(
        db.scalars(select(Payment).where(Payment.folio_id == folio.id).order_by(Payment.id.desc())).all()
    )
    refunds = list(
        db.scalars(
            select(Refund)
            .join(Payment, Payment.id == Refund.payment_id)
            .where(
                Payment.folio_id == folio.id,
                Refund.refund_status.in_(["approved", "processed"]),
            )
        ).all()
    )
    charges_total = round_money(sum((to_decimal(i.line_total) for i in items), ZERO))
    gross_paid = sum(
        (
            to_decimal(p.amount)
            for p in payments
            if p.payment_status
            in {
                PaymentStatus.PAID.value,
                PaymentStatus.PARTIALLY_PAID.value,
                PaymentStatus.PARTIALLY_REFUNDED.value,
            }
        ),
        ZERO,
    )
    refunded_total = sum((to_decimal(r.amount) for r in refunds), ZERO)
    paid_total = round_money(gross_paid - refunded_total)
    remaining_balance = round_money(charges_total - paid_total)
    folio.balance = remaining_balance

    latest_invoice = db.scalar(
        select(Invoice).where(Invoice.folio_id == folio.id).order_by(Invoice.id.desc())
    )
    if remaining_balance <= ZERO:
        pay_state = "paid"
    elif paid_total > ZERO:
        pay_state = "partially_paid"
    else:
        pay_state = "unpaid"

    guest = booking.guest
    room_nums = [br.room.room_number for br in (booking.booking_rooms or []) if br.room]
    return {
        "booking_id": booking.id,
        "booking_reference": booking.booking_reference,
        "booking_status": booking.booking_status,
        "guest_id": booking.guest_id,
        "guest_name": guest.full_name if guest else f"Guest #{booking.guest_id}",
        "guest_phone": guest.phone if guest else "",
        "guest_email": guest.email if guest else None,
        "room_numbers": room_nums,
        "check_in_date": str(booking.check_in_date),
        "check_out_date": str(booking.check_out_date),
        "folio_id": folio.id,
        "folio_status": folio.folio_status,
        "charges_total": str(charges_total),
        "paid_total": str(paid_total),
        "remaining_balance": str(remaining_balance),
        "payment_status": pay_state,
        "latest_invoice_id": latest_invoice.id if latest_invoice else None,
        "latest_invoice_number": latest_invoice.invoice_number if latest_invoice else None,
        "items": [
            {
                "id": it.id,
                "item_type": it.item_type,
                "description": it.description,
                "quantity": str(it.quantity),
                "unit_price": str(it.unit_price),
                "tax_amount": str(it.tax_amount),
                "line_total": str(it.line_total),
            }
            for it in items
        ],
        "payments": [
            {
                "id": p.id,
                "payment_reference": p.payment_reference,
                "amount": str(p.amount),
                "method": p.method,
                "payment_status": p.payment_status,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
            }
            for p in payments
        ],
    }


def list_bills_for_receptionist(db: Session, query: str = "", limit: int = 80) -> list[dict]:
    from app.models.booking import BookingRoom

    bookings = list(
        db.scalars(
            select(Booking)
            .options(
                selectinload(Booking.guest),
                selectinload(Booking.booking_rooms).selectinload(BookingRoom.room),
            )
            .order_by(Booking.id.desc())
            .limit(limit)
        ).all()
    )
    q = query.strip().lower()
    out: list[dict] = []
    for bk in bookings:
        if q:
            g_name = (bk.guest.full_name if bk.guest else "").lower()
            g_phone = (bk.guest.phone if bk.guest else "").lower()
            g_email = (bk.guest.email if bk.guest and bk.guest.email else "").lower()
            ref = bk.booking_reference.lower()
            r_nums = " ".join(br.room.room_number.lower() for br in (bk.booking_rooms or []) if br.room)
            if not (q in g_name or q in g_phone or q in g_email or q in ref or q in r_nums):
                continue
        out.append(build_booking_bill_summary(db, bk))
    db.commit()
    return out


def list_bills_for_customer(db: Session, actor: User) -> list[dict]:
    from app.models.booking import BookingRoom

    bookings = list(
        db.scalars(
            select(Booking)
            .options(
                selectinload(Booking.guest),
                selectinload(Booking.booking_rooms).selectinload(BookingRoom.room),
            )
            .where(Booking.guest.has(user_id=actor.id))
            .order_by(Booking.id.desc())
        ).all()
    )
    out = [build_booking_bill_summary(db, bk) for bk in bookings]
    db.commit()
    return out
