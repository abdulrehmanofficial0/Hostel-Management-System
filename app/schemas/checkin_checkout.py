from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.core.constants import FolioItemType, PaymentMethod


class CheckInRequest(BaseModel):
    verify_identity: bool = True
    document_type: Optional[str] = Field(default=None, max_length=50)
    document_number: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = None


class FolioChargeCreate(BaseModel):
    item_type: FolioItemType = FolioItemType.EXTRA_SERVICE
    description: str = Field(min_length=2, max_length=255)
    quantity: Decimal = Field(default=Decimal("1.00"), gt=0)
    unit_price: Decimal = Field(ge=0)
    tax_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    source_reference: Optional[str] = Field(default=None, max_length=100)


class CheckOutRequest(BaseModel):
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    payment_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    payment_method: PaymentMethod = PaymentMethod.CASH
    provider_reference: Optional[str] = Field(default=None, max_length=150)
    allow_outstanding_balance: bool = False
    notes: Optional[str] = None
