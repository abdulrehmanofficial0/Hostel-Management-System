from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking, BookingGuest
    from app.models.complaint import Complaint
    from app.models.folio import GuestFolio
    from app.models.restaurant import FoodOrder
    from app.models.review import Review
    from app.models.user import User


class Guest(TimestampMixin, Base):
    __tablename__ = "guests"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    phone: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    emergency_contact: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preferences: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    user: Mapped[Optional["User"]] = relationship("User", back_populates="guest_profile")
    documents: Mapped[List["GuestDocument"]] = relationship(
        "GuestDocument", back_populates="guest", cascade="all, delete-orphan"
    )
    bookings: Mapped[List["Booking"]] = relationship("Booking", back_populates="guest")
    booking_participations: Mapped[List["BookingGuest"]] = relationship(
        "BookingGuest", back_populates="guest"
    )
    folios: Mapped[List["GuestFolio"]] = relationship("GuestFolio", back_populates="guest")
    food_orders: Mapped[List["FoodOrder"]] = relationship("FoodOrder", back_populates="guest")
    reviews: Mapped[List["Review"]] = relationship("Review", back_populates="guest")
    complaints: Mapped[List["Complaint"]] = relationship("Complaint", back_populates="guest")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class GuestDocument(TimestampMixin, Base):
    __tablename__ = "guest_documents"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    guest_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("guests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_type: Mapped[str] = mapped_column(String(50), nullable=False)
    document_reference_encrypted: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_key: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verified_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    guest: Mapped["Guest"] = relationship("Guest", back_populates="documents")
    verifier: Mapped[Optional["User"]] = relationship("User", foreign_keys=[verified_by])
