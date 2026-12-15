from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    FolioStatus,
    InvoiceStatus,
    PaymentStatus,
    RefundStatus,
)
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.expense import Expense
from app.models.folio import GuestFolio
from app.models.invoice import Invoice
from app.models.payment import Payment, Refund
from app.models.user import User
from app.repositories.payment_repository import (
    get_payment_by_id,
    get_payment_by_provider_ref,
    get_refund_by_id,
)
from app.schemas.payment import (
    ExpenseCreate,
    PaymentCreate,
    RefundApproveRequest,
    RefundRequestCreate,
)
from app.services.audit_service import record_audit_log
from app.services.billing_service import recalculate_folio_balance
from app.services.hotel_service import get_or_create_default_hotel
from app.utils.date_time import utc_now_naive
from app.utils.money import ZERO, round_money, to_decimal
from app.utils.reference_generator import generate_payment_reference


def record_payment(
    db: Session,
    payload: PaymentCreate,
    actor: User,
    commit: bool = True,
) -> Payment:
    # Idempotency check for provider references
    if payload.provider_reference:
        existing = get_payment_by_provider_ref(db, payload.provider_reference.strip())
        if existing:
            return existing

    folio = db.scalar(
        select(GuestFolio)
        .options(selectinload(GuestFolio.booking))
        .where(GuestFolio.id == payload.folio_id)
    )
    if not folio:
        raise NotFoundError("Guest folio not found")

    recalculate_folio_balance(db, folio.id)
    outstanding = to_decimal(folio.balance)
    amount = to_decimal(payload.amount)

    if amount <= ZERO:
        raise ValidationDomainError("Payment amount must be positive")
    if outstanding <= ZERO:
        raise ConflictError("Folio already has zero outstanding balance")
    if amount > outstanding:
        raise ValidationDomainError(
            f"Payment amount ({amount}) exceeds outstanding balance ({outstanding})"
        )

    invoice_id = payload.invoice_id
    if invoice_id is not None:
        inv = db.scalar(select(Invoice).where(Invoice.id == invoice_id, Invoice.folio_id == folio.id))
        if not inv:
            raise ValidationDomainError("Invoice does not belong to the target folio")

    hotel = get_or_create_default_hotel(db, folio.booking.hotel_id if folio.booking else 1)

    payment = Payment(
        folio_id=folio.id,
        invoice_id=invoice_id,
        payment_reference=generate_payment_reference(),
        amount=amount,
        currency_code=hotel.currency_code,
        method=payload.method.value,
        payment_status=PaymentStatus.PAID.value,
        provider_reference=payload.provider_reference.strip() if payload.provider_reference else None,
        received_by=actor.id,
        paid_at=utc_now_naive(),
    )
    db.add(payment)
    db.flush()

    new_balance = recalculate_folio_balance(db, folio.id)
    if new_balance <= ZERO and folio.folio_status == FolioStatus.OPEN.value:
        folio.folio_status = FolioStatus.SETTLED.value

    if invoice_id is not None:
        inv = db.scalar(select(Invoice).where(Invoice.id == invoice_id))
        if inv:
            inv.invoice_status = (
                InvoiceStatus.PAID.value if new_balance <= ZERO else InvoiceStatus.PARTIALLY_PAID.value
            )

    record_audit_log(
        db,
        user_id=actor.id,
        action="payment.recorded",
        entity_type="payment",
        entity_id=payment.id,
        after_data={
            "folio_id": folio.id,
            "amount": str(amount),
            "method": payment.method,
            "remaining_balance": str(new_balance),
        },
    )
    if commit:
        db.commit()
        db.refresh(payment)
    return payment


def list_payments(db: Session, reconciled: Optional[bool] = None, limit: int = 100) -> list[Payment]:
    stmt = select(Payment)
    if reconciled is not None:
        stmt = stmt.where(Payment.is_reconciled.is_(reconciled))
    return list(db.scalars(stmt.order_by(Payment.id.desc()).limit(limit)).all())


def list_payments_for_customer(db: Session, actor: User) -> list[Payment]:
    stmt = (
        select(Payment)
        .join(GuestFolio, GuestFolio.id == Payment.folio_id)
        .where(GuestFolio.guest.has(user_id=actor.id))
        .order_by(Payment.id.desc())
    )
    return list(db.scalars(stmt).all())


def reconcile_payment(db: Session, payment_id: int, actor: User) -> Payment:
    payment = get_payment_by_id(db, payment_id)
    if not payment:
        raise NotFoundError("Payment not found")
    payment.is_reconciled = True
    payment.reconciled_by = actor.id
    payment.reconciled_at = utc_now_naive()
    record_audit_log(
        db,
        user_id=actor.id,
        action="payment.reconciled",
        entity_type="payment",
        entity_id=payment.id,
    )
    db.commit()
    db.refresh(payment)
    return payment


def _settled_refund_sum(db: Session, payment_id: int) -> Decimal:
    refunds = list(
        db.scalars(
            select(Refund).where(
                Refund.payment_id == payment_id,
                Refund.refund_status.in_(
                    [
                        RefundStatus.PENDING.value,
                        RefundStatus.APPROVED.value,
                        RefundStatus.PROCESSED.value,
                    ]
                ),
            )
        ).all()
    )
    return sum((to_decimal(r.amount) for r in refunds), ZERO)


def request_refund(db: Session, payload: RefundRequestCreate, actor: User) -> Refund:
    payment = get_payment_by_id(db, payload.payment_id)
    if not payment:
        raise NotFoundError("Payment not found")
    if payment.payment_status not in {
        PaymentStatus.PAID.value,
        PaymentStatus.PARTIALLY_REFUNDED.value,
    }:
        raise ConflictError("Only settled payments can be refunded")

    already_claimed = _settled_refund_sum(db, payment.id)
    requested = to_decimal(payload.amount)
    if round_money(already_claimed + requested) > to_decimal(payment.amount):
        raise ValidationDomainError(
            "Requested refund exceeds remaining refundable amount on this payment"
        )

    refund = Refund(
        payment_id=payment.id,
        amount=requested,
        reason=payload.reason.strip(),
        refund_status=RefundStatus.PENDING.value,
        requested_by=actor.id,
    )
    db.add(refund)
    db.flush()
    record_audit_log(
        db,
        user_id=actor.id,
        action="refund.requested",
        entity_type="refund",
        entity_id=refund.id,
        after_data={"payment_id": payment.id, "amount": str(requested)},
    )
    db.commit()
    db.refresh(refund)
    return refund


def approve_or_reject_refund(
    db: Session,
    refund_id: int,
    payload: RefundApproveRequest,
    actor: User,
) -> Refund:
    refund = get_refund_by_id(db, refund_id)
    if not refund:
        raise NotFoundError("Refund request not found")
    if refund.refund_status != RefundStatus.PENDING.value:
        raise ConflictError(f"Refund is already {refund.refund_status}")

    payment = get_payment_by_id(db, refund.payment_id)
    if not payment:
        raise NotFoundError("Linked payment not found")

    if not payload.approve:
        refund.refund_status = RefundStatus.REJECTED.value
        refund.approved_by = actor.id
        record_audit_log(
            db,
            user_id=actor.id,
            action="refund.rejected",
            entity_type="refund",
            entity_id=refund.id,
        )
        db.commit()
        db.refresh(refund)
        return refund

    refund.refund_status = RefundStatus.PROCESSED.value
    refund.approved_by = actor.id
    refund.provider_reference = payload.provider_reference
    refund.processed_at = utc_now_naive()

    processed_sum = sum(
        (
            to_decimal(r.amount)
            for r in db.scalars(
                select(Refund).where(
                    Refund.payment_id == payment.id,
                    Refund.refund_status == RefundStatus.PROCESSED.value,
                )
            ).all()
        ),
        ZERO,
    )
    if processed_sum >= to_decimal(payment.amount):
        payment.payment_status = PaymentStatus.REFUNDED.value
    else:
        payment.payment_status = PaymentStatus.PARTIALLY_REFUNDED.value

    recalculate_folio_balance(db, payment.folio_id)
    record_audit_log(
        db,
        user_id=actor.id,
        action="refund.processed",
        entity_type="refund",
        entity_id=refund.id,
        after_data={"payment_id": payment.id, "amount": str(refund.amount)},
    )
    db.commit()
    db.refresh(refund)
    return refund


def list_pending_refunds(db: Session) -> list[Refund]:
    return list(
        db.scalars(
            select(Refund)
            .where(Refund.refund_status == RefundStatus.PENDING.value)
            .order_by(Refund.id.desc())
        ).all()
    )


def list_refunds(db: Session, limit: int = 100) -> list[Refund]:
    return list(db.scalars(select(Refund).order_by(Refund.id.desc()).limit(limit)).all())


def create_expense(db: Session, payload: ExpenseCreate, actor: User) -> Expense:
    get_or_create_default_hotel(db, payload.hotel_id)
    expense = Expense(
        hotel_id=payload.hotel_id,
        category=payload.category.strip(),
        description=payload.description.strip(),
        amount=to_decimal(payload.amount),
        currency_code=payload.currency_code.upper(),
        expense_date=payload.expense_date,
        reference_number=payload.reference_number,
        recorded_by=actor.id,
    )
    db.add(expense)
    db.flush()
    record_audit_log(
        db,
        user_id=actor.id,
        action="expense.created",
        entity_type="expense",
        entity_id=expense.id,
        after_data={"category": expense.category, "amount": str(expense.amount)},
    )
    db.commit()
    db.refresh(expense)
    return expense


def list_expenses(db: Session, hotel_id: int = 1, limit: int = 100) -> list[Expense]:
    return list(
        db.scalars(
            select(Expense)
            .where(Expense.hotel_id == hotel_id)
            .order_by(Expense.expense_date.desc(), Expense.id.desc())
            .limit(limit)
        ).all()
    )
