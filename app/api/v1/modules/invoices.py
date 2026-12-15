from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_permissions
from app.core.config import BASE_DIR
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.booking_repository import get_booking_by_id
from app.schemas.checkin_checkout import FolioChargeCreate
from app.schemas.invoice import FolioItemOut, GuestFolioOut, InvoiceOut
from app.services import billing_service, hotel_service


router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


@router.get("/folio/{booking_id}", response_model=GuestFolioOut)
def get_booking_folio(
    booking_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("folio.view")),
) -> GuestFolioOut:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    folio = billing_service.get_or_create_folio_for_booking(db, booking)
    db.commit()
    db.refresh(folio)
    return GuestFolioOut.model_validate(folio)


@router.post("/folio/{booking_id}/items", response_model=FolioItemOut, status_code=201)
def add_folio_charge(
    booking_id: int,
    payload: FolioChargeCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("folio.charge.add")),
) -> FolioItemOut:
    booking = get_booking_by_id(db, booking_id)
    if not booking:
        raise NotFoundError("Booking not found")
    folio = billing_service.get_or_create_folio_for_booking(db, booking)
    item = billing_service.add_folio_item(
        db,
        folio_id=folio.id,
        item_type=payload.item_type.value,
        description=payload.description,
        quantity=payload.quantity,
        unit_price=payload.unit_price,
        tax_amount=payload.tax_amount,
        source_reference=payload.source_reference,
        actor_id=actor.id,
    )
    return FolioItemOut.model_validate(item)


@router.post("/folio/{folio_id}/issue", response_model=InvoiceOut, status_code=201)
def issue_invoice(
    folio_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("folio.charge.add")),
) -> InvoiceOut:
    return InvoiceOut.model_validate(
        billing_service.issue_invoice_for_folio(db, folio_id, actor_id=actor.id)
    )


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> InvoiceOut:
    return InvoiceOut.model_validate(
        billing_service.get_invoice_for_actor(db, invoice_id, actor)
    )


@router.get("/{invoice_id}/print", response_class=HTMLResponse)
def print_invoice_html(
    invoice_id: int,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> HTMLResponse:
    invoice = billing_service.get_invoice_for_actor(db, invoice_id, actor)
    hotel = hotel_service.get_or_create_default_hotel(db)
    folio = invoice.folio
    payments = []
    if folio is not None:
        payments = [pay for pay in folio.payments if pay.payment_status == "paid"]
        payments.sort(key=lambda pay: pay.paid_at or pay.id)
    paid_total = sum((pay.amount for pay in payments), start=invoice.total_amount * 0)
    pending_amount = folio.balance if folio is not None else invoice.total_amount - paid_total
    return templates.TemplateResponse(
        request=request,
        name="invoice_print.html",
        context={
            "invoice": invoice,
            "hotel": hotel,
            "folio": invoice.folio,
            "guest": invoice.folio.guest if invoice.folio else None,
            "items": (invoice.snapshot or {}).get("items", []),
            "payments": payments,
            "paid_total": paid_total,
            "pending_amount": pending_amount,
        },
    )
