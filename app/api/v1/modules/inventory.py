from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.inventory import (
    InventoryItemCreate,
    InventoryItemOut,
    StockAdjustmentCreate,
    StockMovementOut,
)
from app.services import inventory_service


router = APIRouter()


@router.get("/items", response_model=List[InventoryItemOut])
def list_items(
    low_stock_only: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.view")),
) -> List[InventoryItemOut]:
    return [
        InventoryItemOut.model_validate(i)
        for i in inventory_service.list_inventory_items(db, low_stock_only=low_stock_only)
    ]


@router.post("/items", response_model=InventoryItemOut, status_code=201)
def create_item(
    payload: InventoryItemCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.manage")),
) -> InventoryItemOut:
    return InventoryItemOut.model_validate(
        inventory_service.create_inventory_item(db, payload)
    )


@router.post("/items/{item_id}/adjust", response_model=StockMovementOut, status_code=201)
def adjust_stock(
    item_id: int,
    payload: StockAdjustmentCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("inventory.manage")),
) -> StockMovementOut:
    return StockMovementOut.model_validate(
        inventory_service.adjust_inventory_stock(db, item_id, payload, actor)
    )


@router.get("/movements", response_model=List[StockMovementOut])
def list_movements(
    item_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.view")),
) -> List[StockMovementOut]:
    return [
        StockMovementOut.model_validate(m)
        for m in inventory_service.list_stock_movements(db, item_id=item_id)
    ]
