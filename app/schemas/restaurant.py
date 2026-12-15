from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import OrderStatus, OrderType
from app.schemas.common import ORMBaseSchema


class MenuCategoryCreate(BaseModel):
    hotel_id: int = 1
    name: str = Field(min_length=2, max_length=100)
    sort_order: int = 0
    is_active: bool = True


class MenuCategoryOut(ORMBaseSchema):
    id: int
    hotel_id: int
    name: str
    sort_order: int
    is_active: bool


class MenuItemCreate(BaseModel):
    category_id: int
    name: str = Field(min_length=2, max_length=150)
    description: Optional[str] = None
    price: Decimal = Field(gt=0)
    is_available: bool = True
    image_url: Optional[str] = Field(default=None, max_length=500)
    dietary_tags: Optional[List[str] | Dict[str, Any]] = None


class MenuItemUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(default=None, gt=0)
    is_available: Optional[bool] = None
    image_url: Optional[str] = Field(default=None, max_length=500)
    dietary_tags: Optional[List[str] | Dict[str, Any]] = None


class MenuItemOut(ORMBaseSchema):
    id: int
    category_id: int
    name: str
    description: Optional[str] = None
    price: Decimal
    is_available: bool
    image_url: Optional[str] = None
    dietary_tags: Optional[List[str] | Dict[str, Any]] = None


class FoodOrderItemInput(BaseModel):
    menu_item_id: int
    quantity: int = Field(ge=1, le=100)
    special_instructions: Optional[str] = None


class FoodOrderCreate(BaseModel):
    guest_id: Optional[int] = None
    room_id: Optional[int] = None
    booking_id: Optional[int] = None
    order_type: OrderType = OrderType.DINE_IN
    items: List[FoodOrderItemInput] = Field(min_length=1)


class FoodOrderStatusUpdate(BaseModel):
    order_status: OrderStatus


class FoodOrderItemOut(ORMBaseSchema):
    id: int
    menu_item_id: int
    item_name_snapshot: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    special_instructions: Optional[str] = None


class FoodOrderOut(ORMBaseSchema):
    id: int
    order_number: str
    guest_id: Optional[int] = None
    room_id: Optional[int] = None
    booking_id: Optional[int] = None
    order_type: str
    order_status: str
    subtotal: Decimal
    tax_total: Decimal
    posted_to_folio: bool
    created_by: int
    created_at: datetime
    items: List[FoodOrderItemOut] = []
