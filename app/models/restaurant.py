from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import OrderStatus, OrderType
from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.guest import Guest
    from app.models.hotel import Hotel
    from app.models.room import Room
    from app.models.user import User


class MenuCategory(TimestampMixin, Base):
    __tablename__ = "menu_categories"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="menu_categories")
    items: Mapped[List["MenuItem"]] = relationship(
        "MenuItem", back_populates="category", cascade="all, delete-orphan"
    )


class MenuItem(TimestampMixin, Base):
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("menu_categories.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    dietary_tags: Mapped[Optional[List[str] | Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    category: Mapped["MenuCategory"] = relationship("MenuCategory", back_populates="items")
    order_items: Mapped[List["FoodOrderItem"]] = relationship(
        "FoodOrderItem", back_populates="menu_item"
    )


class FoodOrder(Base):
    __tablename__ = "food_orders"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    order_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    guest_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("guests.id", ondelete="SET NULL"), index=True, nullable=True
    )
    room_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("rooms.id", ondelete="SET NULL"), index=True, nullable=True
    )
    booking_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("bookings.id", ondelete="SET NULL"), index=True, nullable=True
    )
    order_type: Mapped[str] = mapped_column(
        String(30), default=OrderType.DINE_IN.value, nullable=False
    )
    order_status: Mapped[str] = mapped_column(
        String(30), default=OrderStatus.PLACED.value, index=True, nullable=False
    )
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    tax_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    posted_to_folio: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    guest: Mapped[Optional["Guest"]] = relationship("Guest", back_populates="food_orders")
    room: Mapped[Optional["Room"]] = relationship("Room", back_populates="food_orders")
    booking: Mapped[Optional["Booking"]] = relationship("Booking", back_populates="food_orders")
    creator: Mapped["User"] = relationship("User", foreign_keys=[created_by])
    items: Mapped[List["FoodOrderItem"]] = relationship(
        "FoodOrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class FoodOrderItem(Base):
    __tablename__ = "food_order_items"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("food_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    menu_item_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("menu_items.id", ondelete="RESTRICT"), nullable=False
    )
    item_name_snapshot: Mapped[str] = mapped_column(String(150), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    special_instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    order: Mapped["FoodOrder"] = relationship("FoodOrder", back_populates="items")
    menu_item: Mapped["MenuItem"] = relationship("MenuItem", back_populates="order_items")
