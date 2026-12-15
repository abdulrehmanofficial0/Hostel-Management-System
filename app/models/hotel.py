from datetime import time
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import JSON, Numeric, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPK, TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking, CancellationPolicy
    from app.models.employee import Department
    from app.models.expense import Expense
    from app.models.inventory import InventoryItem
    from app.models.restaurant import MenuCategory
    from app.models.room import Room
    from app.models.room_type import RatePlan, RoomType
    from app.models.supplier import Supplier


class Hotel(TimestampMixin, Base):
    __tablename__ = "hotels"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    timezone: Mapped[str] = mapped_column(String(80), default="UTC", nullable=False)
    currency_code: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    check_in_time: Mapped[time] = mapped_column(Time, default=time(14, 0), nullable=False)
    check_out_time: Mapped[time] = mapped_column(Time, default=time(12, 0), nullable=False)
    tax_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("10.00"), nullable=False
    )
    service_charge_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("5.00"), nullable=False
    )
    settings: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    room_types: Mapped[List["RoomType"]] = relationship(
        "RoomType", back_populates="hotel", cascade="all, delete-orphan"
    )
    rooms: Mapped[List["Room"]] = relationship(
        "Room", back_populates="hotel", cascade="all, delete-orphan"
    )
    rate_plans: Mapped[List["RatePlan"]] = relationship(
        "RatePlan", back_populates="hotel", cascade="all, delete-orphan"
    )
    bookings: Mapped[List["Booking"]] = relationship("Booking", back_populates="hotel")
    cancellation_policies: Mapped[List["CancellationPolicy"]] = relationship(
        "CancellationPolicy", back_populates="hotel", cascade="all, delete-orphan"
    )
    menu_categories: Mapped[List["MenuCategory"]] = relationship(
        "MenuCategory", back_populates="hotel", cascade="all, delete-orphan"
    )
    suppliers: Mapped[List["Supplier"]] = relationship(
        "Supplier", back_populates="hotel", cascade="all, delete-orphan"
    )
    inventory_items: Mapped[List["InventoryItem"]] = relationship(
        "InventoryItem", back_populates="hotel", cascade="all, delete-orphan"
    )
    departments: Mapped[List["Department"]] = relationship(
        "Department", back_populates="hotel", cascade="all, delete-orphan"
    )
    expenses: Mapped[List["Expense"]] = relationship(
        "Expense", back_populates="hotel", cascade="all, delete-orphan"
    )
