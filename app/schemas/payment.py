from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.core.constants import PaymentMethod
from app.schemas.common import ORMBaseSchema


class PaymentCreate(BaseModel):
    folio_id: int
    invoice_id: Optional[int] = None
    amount: Decimal = Field(gt=0)
    method: PaymentMethod
    provider_reference: Optional[str] = Field(default=None, max_length=150)


class PaymentOut(ORMBaseSchema):
    id: int
    folio_id: int
    invoice_id: Optional[int] = None
    payment_reference: str
    amount: Decimal
    currency_code: str
    method: str
    payment_status: str
    provider_reference: Optional[str] = None
    received_by: Optional[int] = None
    is_reconciled: bool
    reconciled_by: Optional[int] = None
    reconciled_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None


class RefundRequestCreate(BaseModel):
    payment_id: int
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=3, max_length=1000)


class RefundApproveRequest(BaseModel):
    approve: bool = True
    provider_reference: Optional[str] = Field(default=None, max_length=150)


class RefundOut(ORMBaseSchema):
    id: int
    payment_id: int
    amount: Decimal
    reason: str
    refund_status: str
    requested_by: Optional[int] = None
    approved_by: Optional[int] = None
    provider_reference: Optional[str] = None
    processed_at: Optional[datetime] = None
    created_at: datetime


class ExpenseCreate(BaseModel):
    hotel_id: int = 1
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=2, max_length=1000)
    amount: Decimal = Field(gt=0)
    currency_code: str = Field(default="USD", min_length=3, max_length=3)
    expense_date: date
    reference_number: Optional[str] = Field(default=None, max_length=80)


class ExpenseOut(ORMBaseSchema):
    id: int
    hotel_id: int
    category: str
    description: str
    amount: Decimal
    currency_code: str
    expense_date: date
    reference_number: Optional[str] = None
    recorded_by: Optional[int] = None
    approved_by: Optional[int] = None
    created_at: datetime
