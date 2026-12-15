from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import BookingSource, BookingStatus
from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin, mysql_table_args
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.complaint import Complaint
    from app.models.folio import GuestFolio
    from app.models.guest import Guest
    from app.models.hotel import Hotel
    from app.models.housekeeping import HousekeepingTask
    from app.models.restaurant import FoodOrder
    from app.models.review import Review
    from app.models.room import Room
    from app.models.room_type import RatePlan
    from app.models.user import User


class Booking(TimestampMixin, Base):
    __tablename__ = "bookings"
    __table_args__ = mysql_table_args(
        Index("ix_bookings_dates", "check_in_date", "check_out_date"),
        Index("ix_bookings_status", "booking_status"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    booking_reference: Mapped[str] = mapped_column(
        String(30), unique=True, index=True, nullable=False
    )
    guest_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("guests.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    created_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    check_in_date: Mapped[date] = mapped_column(Date, nullable=False)
    check_out_date: Mapped[date] = mapped_column(Date, nullable=False)
    adults: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    children: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    booking_status: Mapped[str] = mapped_column(
        String(30), default=BookingStatus.PENDING.value, nullable=False
    )
    source: Mapped[str] = mapped_column(
        String(30), default=BookingSource.ONLINE.value, nullable=False
    )
    special_requests: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    tax_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    discount_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    grand_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    checked_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    checked_out_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="bookings")
    guest: Mapped["Guest"] = relationship("Guest", back_populates="bookings", lazy="selectin")
    creator: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by])
    booking_rooms: Mapped[List["BookingRoom"]] = relationship(
        "BookingRoom",
        back_populates="booking",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    booking_guests: Mapped[List["BookingGuest"]] = relationship(
        "BookingGuest", back_populates="booking", cascade="all, delete-orphan"
    )
    status_history: Mapped[List["BookingStatusHistory"]] = relationship(
        "BookingStatusHistory",
        back_populates="booking",
        order_by="BookingStatusHistory.created_at",
        cascade="all, delete-orphan",
    )
    cancellation: Mapped[Optional["BookingCancellation"]] = relationship(
        "BookingCancellation", back_populates="booking", uselist=False, cascade="all, delete-orphan"
    )
    folio: Mapped[Optional["GuestFolio"]] = relationship(
        "GuestFolio", back_populates="booking", uselist=False
    )
    housekeeping_tasks: Mapped[List["HousekeepingTask"]] = relationship(
        "HousekeepingTask", back_populates="booking"
    )
    food_orders: Mapped[List["FoodOrder"]] = relationship("FoodOrder", back_populates="booking")
    reviews: Mapped[List["Review"]] = relationship("Review", back_populates="booking")
    complaints: Mapped[List["Complaint"]] = relationship("Complaint", back_populates="booking")


class BookingRoom(Base):
    __tablename__ = "booking_rooms"
    __table_args__ = mysql_table_args(Index("ix_booking_rooms_room_booking", "room_id", "booking_id"))

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    room_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("rooms.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    rate_plan_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("rate_plans.id", ondelete="SET NULL"), nullable=True
    )
    adults: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    children: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    nightly_rate: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="booking_rooms")
    room: Mapped["Room"] = relationship("Room", back_populates="booking_rooms", lazy="selectin")
    rate_plan: Mapped[Optional["RatePlan"]] = relationship(
        "RatePlan", back_populates="booking_rooms"
    )


class BookingGuest(Base):
    __tablename__ = "booking_guests"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    guest_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("guests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="booking_guests")
    guest: Mapped["Guest"] = relationship("Guest", back_populates="booking_participations")


class BookingStatusHistory(Base):
    __tablename__ = "booking_status_history"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    old_status: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="status_history")
    changer: Mapped[Optional["User"]] = relationship("User", foreign_keys=[changed_by])


class CancellationPolicy(TimestampMixin, Base):
    __tablename__ = "cancellation_policies"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    policy_rules: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="cancellation_policies")


class BookingCancellation(Base):
    __tablename__ = "booking_cancellations"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    cancelled_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancellation_fee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    refund_due: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    cancelled_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="cancellation")
    actor: Mapped[Optional["User"]] = relationship("User", foreign_keys=[cancelled_by])
