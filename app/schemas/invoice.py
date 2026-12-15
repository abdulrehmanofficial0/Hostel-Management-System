from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.schemas.common import ORMBaseSchema


class FolioItemOut(ORMBaseSchema):
    id: int
    folio_id: int
    item_type: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_amount: Decimal
    line_total: Decimal
    source_reference: Optional[str] = None
    created_at: datetime


class GuestFolioOut(ORMBaseSchema):
    id: int
    booking_id: int
    guest_id: int
    folio_status: str
    opened_at: datetime
    closed_at: Optional[datetime] = None
    balance: Decimal
    items: List[FolioItemOut] = []


class InvoiceOut(ORMBaseSchema):
    id: int
    invoice_number: str
    folio_id: int
    issued_at: datetime
    due_at: Optional[datetime] = None
    subtotal: Decimal
    tax_total: Decimal
    discount_total: Decimal
    total_amount: Decimal
    invoice_status: str
    snapshot: Optional[Dict[str, Any]] = None
