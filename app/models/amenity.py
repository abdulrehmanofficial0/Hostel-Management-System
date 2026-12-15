from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPK, BigIntType

if TYPE_CHECKING:
    from app.models.room_type import RoomType


class RoomTypeAmenity(Base):
    __tablename__ = "room_type_amenities"

    room_type_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("room_types.id", ondelete="CASCADE"), primary_key=True
    )
    amenity_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("amenities.id", ondelete="CASCADE"), primary_key=True
    )


class Amenity(Base):
    __tablename__ = "amenities"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    room_types: Mapped[List["RoomType"]] = relationship(
        "RoomType", secondary="room_type_amenities", back_populates="amenities"
    )
