from datetime import time
from decimal import Decimal
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.schemas.common import AppEmail, ORMBaseSchema


class HotelOut(ORMBaseSchema):
    id: int
    name: str
    email: AppEmail
    phone: str
    address: str
    timezone: str
    currency_code: str
    check_in_time: time
    check_out_time: time
    tax_rate: Decimal
    service_charge_rate: Decimal
    settings: Optional[Dict[str, Any]] = None


class HotelSettingsUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    email: Optional[AppEmail] = None
    phone: Optional[str] = Field(default=None, max_length=30)
    address: Optional[str] = None
    timezone: Optional[str] = Field(default=None, max_length=80)
    currency_code: Optional[str] = Field(default=None, min_length=3, max_length=3)
    check_in_time: Optional[time] = None
    check_out_time: Optional[time] = None
    tax_rate: Optional[Decimal] = Field(default=None, ge=0, le=100)
    service_charge_rate: Optional[Decimal] = Field(default=None, ge=0, le=100)
    settings: Optional[Dict[str, Any]] = None


class CancellationPolicyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    policy_rules: Dict[str, Any]
    is_active: bool = True


class CancellationPolicyOut(ORMBaseSchema):
    id: int
    hotel_id: int
    name: str
    policy_rules: Dict[str, Any]
    is_active: bool
