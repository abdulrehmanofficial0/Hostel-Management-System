from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.core.constants import StockMovementType
from app.schemas.common import AppEmail, ORMBaseSchema


class SupplierCreate(BaseModel):
    hotel_id: int = 1
    name: str = Field(min_length=2, max_length=180)
    contact_person: Optional[str] = Field(default=None, max_length=120)
    email: Optional[AppEmail] = None
    phone: Optional[str] = Field(default=None, max_length=30)
    address: Optional[str] = None


class SupplierOut(ORMBaseSchema):
    id: int
    hotel_id: int
    name: str
    contact_person: Optional[str] = None
    email: Optional[AppEmail] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class InventoryItemCreate(BaseModel):
    hotel_id: int = 1
    supplier_id: Optional[int] = None
    name: str = Field(min_length=2, max_length=150)
    sku: str = Field(min_length=2, max_length=80)
    unit: str = Field(min_length=1, max_length=30)
    quantity_on_hand: Decimal = Field(default=Decimal("0.000"), ge=0)
    reorder_level: Decimal = Field(default=Decimal("0.000"), ge=0)
    unit_cost: Decimal = Field(default=Decimal("0.00"), ge=0)


class InventoryItemOut(ORMBaseSchema):
    id: int
    hotel_id: int
    supplier_id: Optional[int] = None
    name: str
    sku: str
    unit: str
    quantity_on_hand: Decimal
    reorder_level: Decimal
    unit_cost: Decimal


class StockAdjustmentCreate(BaseModel):
    movement_type: StockMovementType
    quantity: Decimal = Field(gt=0)
    reason: str = Field(min_length=2, max_length=500)


class StockMovementOut(ORMBaseSchema):
    id: int
    inventory_item_id: int
    movement_type: str
    quantity: Decimal
    reference_type: Optional[str] = None
    reference_id: Optional[int] = None
    recorded_by: int
    reason: Optional[str] = None
    created_at: datetime


class PurchaseOrderItemInput(BaseModel):
    inventory_item_id: int
    quantity_ordered: Decimal = Field(gt=0)
    unit_cost: Decimal = Field(gt=0)


class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    items: List[PurchaseOrderItemInput] = Field(min_length=1)


class PurchaseOrderItemOut(ORMBaseSchema):
    id: int
    inventory_item_id: int
    quantity_ordered: Decimal
    quantity_received: Decimal
    unit_cost: Decimal
    line_total: Decimal


class PurchaseOrderOut(ORMBaseSchema):
    id: int
    supplier_id: int
    order_number: str
    order_status: str
    total_amount: Decimal
    ordered_by: int
    ordered_at: datetime
    received_at: Optional[datetime] = None
    items: List[PurchaseOrderItemOut] = []
