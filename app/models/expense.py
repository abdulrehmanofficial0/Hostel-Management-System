from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Date, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin

if TYPE_CHECKING:
    from app.models.hotel import Hotel
    from app.models.user import User


class Expense(TimestampMixin, Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency_code: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    reference_number: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    recorded_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="expenses")
    recorder: Mapped[Optional["User"]] = relationship("User", foreign_keys=[recorded_by])
    approver: Mapped[Optional["User"]] = relationship("User", foreign_keys=[approved_by])
