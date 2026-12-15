from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import OrderStatus, RoleName
from app.models.user import User
from app.schemas.restaurant import (
    FoodOrderCreate,
    FoodOrderOut,
    FoodOrderStatusUpdate,
    MenuCategoryOut,
    MenuItemCreate,
    MenuItemOut,
    MenuItemUpdate,
)
from app.services import restaurant_service


router = APIRouter(
    dependencies=[
        Depends(
            require_roles(
                RoleName.RESTAURANT.value,
                RoleName.HOTEL_MANAGER.value,
                RoleName.SUPER_ADMIN.value,
            )
        )
    ]
)


@router.get("/dashboard")
def restaurant_dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.order.view")),
) -> dict:
    orders = restaurant_service.list_food_orders(db)
    return {
        "total_orders": len(orders),
        "active_queue": sum(
            1
            for o in orders
            if o.order_status
            in {
                OrderStatus.PLACED.value,
                OrderStatus.ACCEPTED.value,
                OrderStatus.PREPARING.value,
                OrderStatus.READY.value,
                OrderStatus.OUT_FOR_DELIVERY.value,
            }
        ),
        "recent_orders": [FoodOrderOut.model_validate(o).model_dump() for o in orders[:15]],
    }


@router.get("/menu")
def get_menu(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.order.view")),
) -> dict:
    categories, items = restaurant_service.list_menu(db)
    return {
        "categories": [MenuCategoryOut.model_validate(c).model_dump() for c in categories],
        "items": [MenuItemOut.model_validate(i).model_dump() for i in items],
    }


@router.post("/menu", response_model=MenuItemOut, status_code=201)
def create_menu_item(
    payload: MenuItemCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.menu.manage")),
) -> MenuItemOut:
    return MenuItemOut.model_validate(restaurant_service.create_menu_item(db, payload))


@router.patch("/menu/{item_id}", response_model=MenuItemOut)
def update_menu_item(
    item_id: int,
    payload: MenuItemUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.menu.manage")),
) -> MenuItemOut:
    return MenuItemOut.model_validate(
        restaurant_service.update_menu_item(db, item_id, payload)
    )


@router.get("/orders", response_model=List[FoodOrderOut])
def get_orders(
    status_filter: Optional[str] = None,
    order_type: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.order.view")),
) -> List[FoodOrderOut]:
    orders = restaurant_service.list_food_orders(
        db, status_filter=status_filter, order_type=order_type
    )
    return [FoodOrderOut.model_validate(o) for o in orders]


@router.post("/orders", response_model=FoodOrderOut, status_code=201)
def create_order(
    payload: FoodOrderCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("restaurant.order.manage")),
) -> FoodOrderOut:
    return FoodOrderOut.model_validate(
        restaurant_service.create_food_order(db, payload, actor)
    )


@router.patch("/orders/{order_id}/status", response_model=FoodOrderOut)
def update_order_status(
    order_id: int,
    payload: FoodOrderStatusUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("restaurant.order.manage")),
) -> FoodOrderOut:
    return FoodOrderOut.model_validate(
        restaurant_service.update_food_order_status(db, order_id, payload.order_status, actor)
    )


@router.post("/orders/{order_id}/post-to-folio", response_model=FoodOrderOut)
def post_order_to_folio(
    order_id: int,
    booking_id: Optional[int] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("restaurant.folio.post")),
) -> FoodOrderOut:
    return FoodOrderOut.model_validate(
        restaurant_service.post_order_to_guest_folio(db, order_id, actor, booking_id=booking_id)
    )
