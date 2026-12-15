from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import MaintenanceRequestStatus, Priority
from app.schemas.common import ORMBaseSchema


class MaintenanceRequestCreate(BaseModel):
    room_id: Optional[int] = None
    category: str = Field(default="general", min_length=2, max_length=80)
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=1, max_length=2000)
    priority: Priority = Priority.MEDIUM
    marks_room_out_of_service: bool = False
    estimated_cost: Optional[Decimal] = Field(default=None, ge=0)


class MaintenanceRequestUpdate(BaseModel):
    assigned_to: Optional[int] = None
    priority: Optional[Priority] = None
    request_status: Optional[MaintenanceRequestStatus] = None
    marks_room_out_of_service: Optional[bool] = None
    estimated_cost: Optional[Decimal] = Field(default=None, ge=0)
    actual_cost: Optional[Decimal] = Field(default=None, ge=0)


class MaintenanceLogCreate(BaseModel):
    work_note: str = Field(min_length=2, max_length=2000)
    parts_used: Optional[Dict[str, Any]] = None


class MaintenanceLogOut(ORMBaseSchema):
    id: int
    request_id: int
    user_id: int
    work_note: str
    parts_used: Optional[Dict[str, Any]] = None
    logged_at: datetime


class MaintenanceCompleteRequest(BaseModel):
    actual_cost: Optional[Decimal] = Field(default=None, ge=0)
    release_room_to_dirty: bool = True
    work_note: Optional[str] = None


class MaintenanceRequestOut(ORMBaseSchema):
    id: int
    room_id: Optional[int] = None
    reported_by: int
    assigned_to: Optional[int] = None
    category: str
    title: str
    description: str
    priority: str
    request_status: str
    marks_room_out_of_service: bool
    estimated_cost: Optional[Decimal] = None
    actual_cost: Optional[Decimal] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    logs: List[MaintenanceLogOut] = []


class DamageBillingRequest(BaseModel):
    booking_id: Optional[int] = None
    amount: Decimal = Field(gt=0)
    description: Optional[str] = Field(default=None, max_length=255)
    tax_amount: Decimal = Field(default=Decimal("0.00"), ge=0)


class DamageReportOut(BaseModel):
    id: int
    room_id: Optional[int] = None
    room_number: Optional[str] = None
    reported_by: int
    reporter_name: str
    category: str
    title: str
    description: str
    priority: str
    request_status: str
    marks_room_out_of_service: bool
    estimated_cost: Optional[Decimal] = None
    actual_cost: Optional[Decimal] = None
    created_at: datetime
    suggested_booking_id: Optional[int] = None
    suggested_booking_reference: Optional[str] = None
    suggested_guest_name: Optional[str] = None
    already_billed: bool = False
    billed_folio_id: Optional[int] = None
    billed_amount: Optional[Decimal] = None
