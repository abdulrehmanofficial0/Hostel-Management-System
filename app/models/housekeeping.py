from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, Optional

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import HousekeepingTaskStatus, HousekeepingTaskType, Priority
from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.room import Room
    from app.models.user import User


class HousekeepingTask(TimestampMixin, Base):
    __tablename__ = "housekeeping_tasks"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("rooms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    booking_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="SET NULL"), index=True, nullable=True
    )
    assigned_to: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    task_type: Mapped[str] = mapped_column(
        String(50), default=HousekeepingTaskType.CHECKOUT_CLEANING.value, nullable=False
    )
    priority: Mapped[str] = mapped_column(String(20), default=Priority.MEDIUM.value, nullable=False)
    task_status: Mapped[str] = mapped_column(
        String(30), default=HousekeepingTaskStatus.PENDING.value, index=True, nullable=False
    )
    due_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    room: Mapped["Room"] = relationship("Room", back_populates="housekeeping_tasks")
    booking: Mapped[Optional["Booking"]] = relationship(
        "Booking", back_populates="housekeeping_tasks"
    )
    assignee: Mapped[Optional["User"]] = relationship("User", foreign_keys=[assigned_to])


class RoomInspection(Base):
    __tablename__ = "room_inspections"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("rooms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    task_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("housekeeping_tasks.id", ondelete="SET NULL"), nullable=True
    )
    inspected_by: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    inspection_status: Mapped[str] = mapped_column(String(30), nullable=False)
    checklist: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    inspected_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    room: Mapped["Room"] = relationship("Room", back_populates="inspections")
    inspector: Mapped["User"] = relationship("User", foreign_keys=[inspected_by])
