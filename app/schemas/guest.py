from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.schemas.common import AppEmail, ORMBaseSchema


class GuestCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: Optional[AppEmail] = None
    phone: str = Field(min_length=7, max_length=30)
    address: Optional[str] = None
    emergency_contact: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class GuestUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[AppEmail] = None
    phone: Optional[str] = Field(default=None, min_length=7, max_length=30)
    address: Optional[str] = None
    emergency_contact: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class GuestOut(ORMBaseSchema):
    id: int
    user_id: Optional[int] = None
    first_name: str
    last_name: str
    email: Optional[AppEmail] = None
    phone: str
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None
    created_at: datetime


class GuestStaffOut(GuestOut):
    notes: Optional[str] = None


class GuestDocumentCreate(BaseModel):
    document_type: str = Field(min_length=2, max_length=50)
    document_number: str = Field(min_length=3, max_length=100)
    storage_key: Optional[str] = Field(default=None, max_length=500)


class GuestDocumentMaskedOut(ORMBaseSchema):
    id: int
    guest_id: int
    document_type: str
    masked_reference: str
    verified_by: Optional[int] = None
    verified_at: Optional[datetime] = None
