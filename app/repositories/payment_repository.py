from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.payment import Payment, Refund


def get_payment_by_id(db: Session, payment_id: int) -> Optional[Payment]:
    return db.scalar(select(Payment).where(Payment.id == payment_id))


def get_payment_by_provider_ref(db: Session, provider_reference: str) -> Optional[Payment]:
    return db.scalar(
        select(Payment).where(Payment.provider_reference == provider_reference)
    )


def get_refund_by_id(db: Session, refund_id: int) -> Optional[Refund]:
    return db.scalar(select(Refund).where(Refund.id == refund_id))
