from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import FolioStatus
from app.models.base import Base, BigIntPK, BigIntType
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.guest import Guest
    from app.models.invoice import Invoice
    from app.models.payment import Payment


class GuestFolio(Base):
    __tablename__ = "guest_folios"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    guest_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("guests.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    folio_status: Mapped[str] = mapped_column(
        String(30), default=FolioStatus.OPEN.value, index=True, nullable=False
    )
    opened_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )

    booking: Mapped["Booking"] = relationship("Booking", back_populates="folio")
    guest: Mapped["Guest"] = relationship("Guest", back_populates="folios")
    items: Mapped[List["FolioItem"]] = relationship(
        "FolioItem",
        back_populates="folio",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    invoices: Mapped[List["Invoice"]] = relationship("Invoice", back_populates="folio")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="folio")


class FolioItem(Base):
    __tablename__ = "folio_items"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    folio_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("guest_folios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    item_type: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("1.00"), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    source_reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    folio: Mapped["GuestFolio"] = relationship("GuestFolio", back_populates="items")
