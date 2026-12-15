from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ComplaintStatus
from app.models.base import Base, BigIntPK, BigIntType
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.guest import Guest
    from app.models.user import User


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    guest_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("guests.id", ondelete="SET NULL"), index=True, nullable=True
    )
    booking_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="SET NULL"), index=True, nullable=True
    )
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    complaint_status: Mapped[str] = mapped_column(
        String(30), default=ComplaintStatus.OPEN.value, index=True, nullable=False
    )
    assigned_to: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolution_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    guest: Mapped[Optional["Guest"]] = relationship("Guest", back_populates="complaints")
    booking: Mapped[Optional["Booking"]] = relationship("Booking", back_populates="complaints")
    assignee: Mapped[Optional["User"]] = relationship("User", foreign_keys=[assigned_to])
