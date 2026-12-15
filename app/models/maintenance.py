from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import MaintenanceRequestStatus, Priority
from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.room import Room
    from app.models.user import User


class MaintenanceRequest(TimestampMixin, Base):
    __tablename__ = "maintenance_requests"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    room_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("rooms.id", ondelete="SET NULL"), index=True, nullable=True
    )
    reported_by: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    assigned_to: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    category: Mapped[str] = mapped_column(String(80), default="general", nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default=Priority.MEDIUM.value, nullable=False)
    request_status: Mapped[str] = mapped_column(
        String(30), default=MaintenanceRequestStatus.OPEN.value, index=True, nullable=False
    )
    marks_room_out_of_service: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    estimated_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    actual_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    room: Mapped[Optional["Room"]] = relationship("Room", back_populates="maintenance_requests")
    reporter: Mapped["User"] = relationship("User", foreign_keys=[reported_by])
    assignee: Mapped[Optional["User"]] = relationship("User", foreign_keys=[assigned_to])
    logs: Mapped[List["MaintenanceLog"]] = relationship(
        "MaintenanceLog",
        back_populates="request",
        order_by="MaintenanceLog.logged_at",
        cascade="all, delete-orphan",
    )


class MaintenanceLog(Base):
    __tablename__ = "maintenance_logs"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("maintenance_requests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    work_note: Mapped[str] = mapped_column(Text, nullable=False)
    parts_used: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    logged_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    request: Mapped["MaintenanceRequest"] = relationship("MaintenanceRequest", back_populates="logs")
    author: Mapped["User"] = relationship("User", foreign_keys=[user_id])
