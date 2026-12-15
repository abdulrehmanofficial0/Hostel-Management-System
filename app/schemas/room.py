from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import RoomOperationalStatus
from app.schemas.common import ORMBaseSchema


class AmenityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)


class AmenityOut(ORMBaseSchema):
    id: int
    name: str
    description: Optional[str] = None


class RoomImageCreate(BaseModel):
    image_url: str = Field(min_length=1, max_length=500)
    alt_text: Optional[str] = Field(default=None, max_length=255)
    sort_order: int = 0


class RoomImageOut(ORMBaseSchema):
    id: int
    image_url: str
    alt_text: Optional[str] = None
    sort_order: int


class RoomTypeCreate(BaseModel):
    hotel_id: int = 1
    name: str = Field(min_length=2, max_length=100)
    description: str = ""
    max_adults: int = Field(default=2, ge=1, le=20)
    max_children: int = Field(default=1, ge=0, le=20)
    base_price: Decimal = Field(gt=0)
    is_active: bool = True
    amenity_ids: List[int] = []


class RoomTypeUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = None
    max_adults: Optional[int] = Field(default=None, ge=1, le=20)
    max_children: Optional[int] = Field(default=None, ge=0, le=20)
    base_price: Optional[Decimal] = Field(default=None, gt=0)
    is_active: Optional[bool] = None
    amenity_ids: Optional[List[int]] = None


class RoomTypeOut(ORMBaseSchema):
    id: int
    hotel_id: int
    name: str
    description: str
    max_adults: int
    max_children: int
    base_price: Decimal
    is_active: bool
    amenities: List[AmenityOut] = []
    images: List[RoomImageOut] = []


class RatePlanCreate(BaseModel):
    hotel_id: int = 1
    room_type_id: int
    name: str = Field(min_length=2, max_length=100)
    nightly_price: Decimal = Field(gt=0)
    valid_from: Optional[date] = None
    valid_to: Optional[date] = None
    conditions: Optional[Dict[str, Any]] = None
    is_active: bool = True


class RatePlanOut(ORMBaseSchema):
    id: int
    hotel_id: int
    room_type_id: int
    name: str
    nightly_price: Decimal
    valid_from: Optional[date] = None
    valid_to: Optional[date] = None
    conditions: Optional[Dict[str, Any]] = None
    is_active: bool


class RoomCreate(BaseModel):
    hotel_id: int = 1
    room_type_id: int
    room_number: str = Field(min_length=1, max_length=20)
    floor_number: int = Field(default=1, ge=0, le=200)
    operational_status: RoomOperationalStatus = RoomOperationalStatus.AVAILABLE
    capacity_override: Optional[int] = Field(default=None, ge=1, le=20)
    notes: Optional[str] = None


class RoomUpdate(BaseModel):
    room_type_id: Optional[int] = None
    room_number: Optional[str] = Field(default=None, min_length=1, max_length=20)
    floor_number: Optional[int] = Field(default=None, ge=0, le=200)
    operational_status: Optional[RoomOperationalStatus] = None
    capacity_override: Optional[int] = Field(default=None, ge=1, le=20)
    notes: Optional[str] = None


class RoomStatusUpdate(BaseModel):
    operational_status: RoomOperationalStatus
    notes: Optional[str] = None


class RoomOut(ORMBaseSchema):
    id: int
    hotel_id: int
    room_type_id: int
    room_number: str
    floor_number: int
    operational_status: str
    display_status: Optional[str] = None
    current_guest_name: Optional[str] = None
    capacity_override: Optional[int] = None
    notes: Optional[str] = None
    room_type: Optional[RoomTypeOut] = None


class AvailableRoomOut(BaseModel):
    room: RoomOut
    nightly_rate: Decimal
    nights: int
    estimated_subtotal: Decimal
    estimated_tax: Decimal
    estimated_total: Decimal
    applied_rate_plan_id: Optional[int] = None
