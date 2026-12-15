from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import PurchaseOrderStatus, StockMovementType
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.inventory import InventoryItem, StockMovement
from app.models.supplier import PurchaseOrder, PurchaseOrderItem, Supplier
from app.models.user import User
from app.schemas.inventory import (
    InventoryItemCreate,
    PurchaseOrderCreate,
    StockAdjustmentCreate,
    SupplierCreate,
)
from app.utils.date_time import utc_now_naive
from app.utils.money import ZERO, round_money, to_decimal
from app.utils.reference_generator import generate_po_number


def list_suppliers(db: Session, hotel_id: int = 1) -> list[Supplier]:
    return list(
        db.scalars(select(Supplier).where(Supplier.hotel_id == hotel_id).order_by(Supplier.name)).all()
    )


def create_supplier(db: Session, payload: SupplierCreate) -> Supplier:
    supplier = Supplier(
        hotel_id=payload.hotel_id,
        name=payload.name.strip(),
        contact_person=payload.contact_person,
        email=payload.email.strip().lower() if payload.email else None,
        phone=payload.phone,
        address=payload.address,
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


def list_inventory_items(
    db: Session, hotel_id: int = 1, low_stock_only: bool = False
) -> list[InventoryItem]:
    stmt = select(InventoryItem).where(InventoryItem.hotel_id == hotel_id)
    if low_stock_only:
        stmt = stmt.where(InventoryItem.quantity_on_hand <= InventoryItem.reorder_level)
    return list(db.scalars(stmt.order_by(InventoryItem.name)).all())


def create_inventory_item(db: Session, payload: InventoryItemCreate) -> InventoryItem:
    if db.scalar(select(InventoryItem).where(InventoryItem.sku == payload.sku.strip())):
        raise ConflictError("Inventory SKU already exists")
    item = InventoryItem(
        hotel_id=payload.hotel_id,
        supplier_id=payload.supplier_id,
        name=payload.name.strip(),
        sku=payload.sku.strip(),
        unit=payload.unit.strip(),
        quantity_on_hand=Decimal(str(payload.quantity_on_hand)),
        reorder_level=Decimal(str(payload.reorder_level)),
        unit_cost=to_decimal(payload.unit_cost),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def adjust_inventory_stock(
    db: Session,
    item_id: int,
    payload: StockAdjustmentCreate,
    actor: User,
) -> StockMovement:
    item = db.scalar(select(InventoryItem).where(InventoryItem.id == item_id))
    if not item:
        raise NotFoundError("Inventory item not found")

    qty = Decimal(str(payload.quantity))
    outbound = {
        StockMovementType.ISSUE,
        StockMovementType.ADJUSTMENT_OUT,
        StockMovementType.WASTE,
    }
    if payload.movement_type in outbound:
        if Decimal(str(item.quantity_on_hand)) < qty:
            raise ValidationDomainError("Insufficient stock on hand for outbound adjustment")
        item.quantity_on_hand = Decimal(str(item.quantity_on_hand)) - qty
    else:
        item.quantity_on_hand = Decimal(str(item.quantity_on_hand)) + qty

    movement = StockMovement(
        inventory_item_id=item.id,
        movement_type=payload.movement_type.value,
        quantity=qty,
        reference_type="manual_adjustment",
        recorded_by=actor.id,
        reason=payload.reason.strip(),
    )
    db.add(movement)
    db.commit()
    db.refresh(movement)
    return movement


def list_stock_movements(db: Session, item_id: Optional[int] = None) -> list[StockMovement]:
    stmt = select(StockMovement)
    if item_id is not None:
        stmt = stmt.where(StockMovement.inventory_item_id == item_id)
    return list(db.scalars(stmt.order_by(StockMovement.id.desc()).limit(100)).all())


def create_purchase_order(db: Session, payload: PurchaseOrderCreate, actor: User) -> PurchaseOrder:
    supplier = db.scalar(select(Supplier).where(Supplier.id == payload.supplier_id))
    if not supplier:
        raise NotFoundError("Supplier not found")

    total = ZERO
    po_items: list[PurchaseOrderItem] = []
    for line in payload.items:
        inv = db.scalar(select(InventoryItem).where(InventoryItem.id == line.inventory_item_id))
        if not inv:
            raise NotFoundError(f"Inventory item #{line.inventory_item_id} not found")
        line_total = round_money(Decimal(str(line.quantity_ordered)) * to_decimal(line.unit_cost))
        total = round_money(total + line_total)
        po_items.append(
            PurchaseOrderItem(
                inventory_item_id=inv.id,
                quantity_ordered=line.quantity_ordered,
                quantity_received=Decimal("0.000"),
                unit_cost=to_decimal(line.unit_cost),
                line_total=line_total,
            )
        )

    po = PurchaseOrder(
        supplier_id=supplier.id,
        order_number=generate_po_number(),
        order_status=PurchaseOrderStatus.ORDERED.value,
        total_amount=total,
        ordered_by=actor.id,
    )
    po.items = po_items
    db.add(po)
    db.commit()
    return db.scalar(
        select(PurchaseOrder)
        .options(selectinload(PurchaseOrder.items))
        .where(PurchaseOrder.id == po.id)
    ) or po


def receive_purchase_order(db: Session, po_id: int, actor: User) -> PurchaseOrder:
    po = db.scalar(
        select(PurchaseOrder)
        .options(selectinload(PurchaseOrder.items))
        .where(PurchaseOrder.id == po_id)
    )
    if not po:
        raise NotFoundError("Purchase order not found")
    if po.order_status == PurchaseOrderStatus.RECEIVED.value:
        raise ConflictError("Purchase order already received")

    for line in po.items:
        remaining = Decimal(str(line.quantity_ordered)) - Decimal(str(line.quantity_received))
        if remaining > 0:
            inv = db.scalar(select(InventoryItem).where(InventoryItem.id == line.inventory_item_id))
            if inv:
                inv.quantity_on_hand = Decimal(str(inv.quantity_on_hand)) + remaining
                inv.unit_cost = line.unit_cost
                db.add(
                    StockMovement(
                        inventory_item_id=inv.id,
                        movement_type=StockMovementType.RECEIPT.value,
                        quantity=remaining,
                        reference_type="purchase_order",
                        reference_id=po.id,
                        recorded_by=actor.id,
                        reason=f"Received PO {po.order_number}",
                    )
                )
            line.quantity_received = line.quantity_ordered

    po.order_status = PurchaseOrderStatus.RECEIVED.value
    po.received_at = utc_now_naive()
    db.commit()
    db.refresh(po)
    return po
