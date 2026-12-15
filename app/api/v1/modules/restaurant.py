from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_permissions
from app.models.user import User
from app.schemas.restaurant import (
    FoodOrderCreate,
    FoodOrderOut,
    FoodOrderStatusUpdate,
    MenuCategoryCreate,
    MenuCategoryOut,
    MenuItemCreate,
    MenuItemOut,
    MenuItemUpdate,
)
from app.services import guest_service, restaurant_service


router = APIRouter()


@router.get("/menu")
def get_menu(db: Session = Depends(get_db)) -> dict:
    categories, items = restaurant_service.list_menu(db)
    return {
        "categories": [MenuCategoryOut.model_validate(c).model_dump() for c in categories],
        "items": [MenuItemOut.model_validate(i).model_dump() for i in items],
    }


@router.post("/menu/categories", response_model=MenuCategoryOut, status_code=201)
def create_category(
    payload: MenuCategoryCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.menu.manage")),
) -> MenuCategoryOut:
    return MenuCategoryOut.model_validate(restaurant_service.create_menu_category(db, payload))


@router.post("/menu/items", response_model=MenuItemOut, status_code=201)
def create_item(
    payload: MenuItemCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.menu.manage")),
) -> MenuItemOut:
    return MenuItemOut.model_validate(restaurant_service.create_menu_item(db, payload))


@router.patch("/menu/items/{item_id}", response_model=MenuItemOut)
def update_item(
    item_id: int,
    payload: MenuItemUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("restaurant.menu.manage")),
) -> MenuItemOut:
    return MenuItemOut.model_validate(
        restaurant_service.update_menu_item(db, item_id, payload)
    )


@router.get("/orders", response_model=List[FoodOrderOut])
def list_orders(
    status_filter: Optional[str] = None,
    order_type: Optional[str] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> List[FoodOrderOut]:
    if "restaurant.order.view" in actor.permission_codes or "super_admin" in actor.role_names:
        orders = restaurant_service.list_food_orders(
            db, status_filter=status_filter, order_type=order_type
        )
    else:
        guest = guest_service.get_or_create_guest_for_user(db, actor)
        db.commit()
        orders = restaurant_service.list_food_orders(
            db, status_filter=status_filter, order_type=order_type, guest_id=guest.id
        )
    return [FoodOrderOut.model_validate(o) for o in orders]


@router.post("/orders", response_model=FoodOrderOut, status_code=201)
def place_order(
    payload: FoodOrderCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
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
def post_to_folio(
    order_id: int,
    booking_id: Optional[int] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("restaurant.folio.post")),
) -> FoodOrderOut:
    return FoodOrderOut.model_validate(
        restaurant_service.post_order_to_guest_folio(db, order_id, actor, booking_id=booking_id)
    )
