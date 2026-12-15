from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import Boolean, Date, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin

if TYPE_CHECKING:
    from app.models.amenity import Amenity
    from app.models.booking import BookingRoom
    from app.models.hotel import Hotel
    from app.models.room import Room


class RoomType(TimestampMixin, Base):
    __tablename__ = "room_types"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    max_adults: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    max_children: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    base_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="room_types")
    rooms: Mapped[List["Room"]] = relationship("Room", back_populates="room_type")
    amenities: Mapped[List["Amenity"]] = relationship(
        "Amenity",
        secondary="room_type_amenities",
        back_populates="room_types",
        lazy="selectin",
    )
    images: Mapped[List["RoomImage"]] = relationship(
        "RoomImage",
        back_populates="room_type",
        order_by="RoomImage.sort_order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    rate_plans: Mapped[List["RatePlan"]] = relationship(
        "RatePlan", back_populates="room_type", cascade="all, delete-orphan"
    )


class RoomImage(Base):
    __tablename__ = "room_images"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    room_type_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("room_types.id", ondelete="CASCADE"), index=True, nullable=False
    )
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    room_type: Mapped["RoomType"] = relationship("RoomType", back_populates="images")


class RatePlan(TimestampMixin, Base):
    __tablename__ = "rate_plans"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    room_type_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("room_types.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    nightly_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    valid_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    valid_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    conditions: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="rate_plans")
    room_type: Mapped["RoomType"] = relationship("RoomType", back_populates="rate_plans")
    booking_rooms: Mapped[List["BookingRoom"]] = relationship(
        "BookingRoom", back_populates="rate_plan"
    )
