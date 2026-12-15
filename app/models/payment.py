from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import PaymentStatus, RefundStatus
from app.models.base import Base, BigIntPK, BigIntType
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.folio import GuestFolio
    from app.models.invoice import Invoice
    from app.models.user import User


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    folio_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("guest_folios.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    invoice_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("invoices.id", ondelete="SET NULL"), index=True, nullable=True
    )
    payment_reference: Mapped[str] = mapped_column(
        String(80), unique=True, index=True, nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency_code: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    method: Mapped[str] = mapped_column(String(30), nullable=False)
    payment_status: Mapped[str] = mapped_column(
        String(30), default=PaymentStatus.PAID.value, index=True, nullable=False
    )
    provider_reference: Mapped[Optional[str]] = mapped_column(
        String(150), unique=True, nullable=True
    )
    received_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_reconciled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reconciled_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reconciled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=utc_now_naive, nullable=True)

    folio: Mapped["GuestFolio"] = relationship("GuestFolio", back_populates="payments")
    invoice: Mapped[Optional["Invoice"]] = relationship("Invoice", back_populates="payments")
    receiver: Mapped[Optional["User"]] = relationship("User", foreign_keys=[received_by])
    reconciler: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reconciled_by])
    refunds: Mapped[List["Refund"]] = relationship("Refund", back_populates="payment")


class Refund(Base):
    __tablename__ = "refunds"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    payment_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("payments.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    refund_status: Mapped[str] = mapped_column(
        String(30), default=RefundStatus.PENDING.value, index=True, nullable=False
    )
    requested_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    provider_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    payment: Mapped["Payment"] = relationship("Payment", back_populates="refunds")
    requester: Mapped[Optional["User"]] = relationship("User", foreign_keys=[requested_by])
    approver: Mapped[Optional["User"]] = relationship("User", foreign_keys=[approved_by])
