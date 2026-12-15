from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.core.constants import BookingSource
from app.schemas.common import AppEmail, ORMBaseSchema
from app.schemas.guest import GuestOut


class BookingRoomInput(BaseModel):
    room_id: int
    rate_plan_id: Optional[int] = None
    adults: int = Field(default=1, ge=1, le=20)
    children: int = Field(default=0, ge=0, le=20)


class WalkInGuestInput(BaseModel):
    guest_id: Optional[int] = None
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[AppEmail] = None
    phone: Optional[str] = Field(default=None, min_length=7, max_length=30)
    address: Optional[str] = None


class BookingCreateRequest(BaseModel):
    hotel_id: int = 1
    check_in_date: date
    check_out_date: date
    adults: int = Field(default=1, ge=1, le=40)
    children: int = Field(default=0, ge=0, le=40)
    rooms: List[BookingRoomInput] = Field(min_length=1)
    special_requests: Optional[str] = None
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    source: BookingSource = BookingSource.ONLINE


class WalkInBookingCreateRequest(BaseModel):
    hotel_id: int = 1
    guest: WalkInGuestInput
    check_in_date: date
    check_out_date: date
    adults: int = Field(default=1, ge=1, le=40)
    children: int = Field(default=0, ge=0, le=40)
    rooms: List[BookingRoomInput] = Field(min_length=1)
    special_requests: Optional[str] = None
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    confirm_immediately: bool = True


class BookingModifyRequest(BaseModel):
    check_in_date: Optional[date] = None
    check_out_date: Optional[date] = None
    adults: Optional[int] = Field(default=None, ge=1, le=40)
    children: Optional[int] = Field(default=None, ge=0, le=40)
    special_requests: Optional[str] = None
    booking_status: Optional[str] = None


class AssignRoomRequest(BaseModel):
    old_room_id: int
    new_room_id: int


class BookingCancelRequest(BaseModel):
    reason: Optional[str] = None


class BookingRoomOut(ORMBaseSchema):
    id: int
    room_id: int
    rate_plan_id: Optional[int] = None
    adults: int
    children: int
    nightly_rate: Decimal
    line_total: Decimal


class BookingStatusHistoryOut(ORMBaseSchema):
    id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by: Optional[int] = None
    reason: Optional[str] = None
    created_at: datetime


class BookingCancellationOut(ORMBaseSchema):
    id: int
    booking_id: int
    cancelled_by: Optional[int] = None
    reason: Optional[str] = None
    cancellation_fee: Decimal
    refund_due: Decimal
    cancelled_at: datetime


class BookingOut(ORMBaseSchema):
    id: int
    hotel_id: int
    booking_reference: str
    guest_id: int
    created_by: Optional[int] = None
    check_in_date: date
    check_out_date: date
    adults: int
    children: int
    booking_status: str
    source: str
    special_requests: Optional[str] = None
    subtotal: Decimal
    tax_total: Decimal
    discount_total: Decimal
    grand_total: Decimal
    checked_in_at: Optional[datetime] = None
    checked_out_at: Optional[datetime] = None
    created_at: datetime
    guest: Optional[GuestOut] = None
    booking_rooms: List[BookingRoomOut] = []
