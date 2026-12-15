from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import RoomOperationalStatus
from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin, mysql_table_args

if TYPE_CHECKING:
    from app.models.booking import BookingRoom
    from app.models.hotel import Hotel
    from app.models.housekeeping import HousekeepingTask, RoomInspection
    from app.models.maintenance import MaintenanceRequest
    from app.models.restaurant import FoodOrder
    from app.models.room_type import RoomType


class Room(TimestampMixin, Base):
    __tablename__ = "rooms"
    __table_args__ = mysql_table_args(
        UniqueConstraint("hotel_id", "room_number", name="uq_rooms_hotel_room_number"),
        Index("ix_rooms_operational_status", "operational_status"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    room_type_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("room_types.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    room_number: Mapped[str] = mapped_column(String(20), nullable=False)
    floor_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    operational_status: Mapped[str] = mapped_column(
        String(30), default=RoomOperationalStatus.AVAILABLE.value, nullable=False
    )
    capacity_override: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="rooms")
    room_type: Mapped["RoomType"] = relationship(
        "RoomType", back_populates="rooms", lazy="selectin"
    )
    booking_rooms: Mapped[List["BookingRoom"]] = relationship(
        "BookingRoom", back_populates="room"
    )
    housekeeping_tasks: Mapped[List["HousekeepingTask"]] = relationship(
        "HousekeepingTask", back_populates="room"
    )
    inspections: Mapped[List["RoomInspection"]] = relationship(
        "RoomInspection", back_populates="room"
    )
    maintenance_requests: Mapped[List["MaintenanceRequest"]] = relationship(
        "MaintenanceRequest", back_populates="room"
    )
    food_orders: Mapped[List["FoodOrder"]] = relationship("FoodOrder", back_populates="room")
