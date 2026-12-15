from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.inventory import (
    PurchaseOrderCreate,
    PurchaseOrderOut,
    SupplierCreate,
    SupplierOut,
)
from app.services import inventory_service


router = APIRouter()


@router.get("", response_model=List[SupplierOut])
def list_suppliers(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.view")),
) -> List[SupplierOut]:
    return [SupplierOut.model_validate(s) for s in inventory_service.list_suppliers(db)]


@router.post("", response_model=SupplierOut, status_code=201)
def create_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.manage")),
) -> SupplierOut:
    return SupplierOut.model_validate(inventory_service.create_supplier(db, payload))


@router.post("/purchase-orders", response_model=PurchaseOrderOut, status_code=201)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("inventory.manage")),
) -> PurchaseOrderOut:
    return PurchaseOrderOut.model_validate(
        inventory_service.create_purchase_order(db, payload, actor)
    )


@router.post("/purchase-orders/{po_id}/receive", response_model=PurchaseOrderOut)
def receive_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("inventory.manage")),
) -> PurchaseOrderOut:
    return PurchaseOrderOut.model_validate(
        inventory_service.receive_purchase_order(db, po_id, actor)
    )
