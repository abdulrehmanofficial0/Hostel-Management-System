from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ModerationStatus
from app.models.base import Base, BigIntPK, BigIntType
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.guest import Guest


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    guest_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("guests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    moderation_status: Mapped[str] = mapped_column(
        String(30), default=ModerationStatus.PENDING.value, index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="reviews")
    guest: Mapped["Guest"] = relationship("Guest", back_populates="reviews")
