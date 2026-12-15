from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    BookingStatus,
    FolioItemType,
    OrderStatus,
    OrderType,
    RoleName,
)
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationDomainError
from app.models.booking import Booking
from app.models.restaurant import FoodOrder, FoodOrderItem, MenuCategory, MenuItem
from app.models.user import User
from app.schemas.restaurant import (
    FoodOrderCreate,
    MenuCategoryCreate,
    MenuItemCreate,
    MenuItemUpdate,
)
from app.services.audit_service import record_audit_log
from app.services.billing_service import (
    add_folio_item,
    get_or_create_folio_for_booking,
    issue_invoice_for_folio,
)
from app.services.guest_service import get_or_create_guest_for_user
from app.services.hotel_service import get_or_create_default_hotel
from app.services.notification_service import notify_roles
from app.utils.money import ZERO, percent_of, round_money, to_decimal
from app.utils.reference_generator import generate_order_number


def list_menu(db: Session, hotel_id: int = 1) -> tuple[list[MenuCategory], list[MenuItem]]:
    categories = list(
        db.scalars(
            select(MenuCategory)
            .where(MenuCategory.hotel_id == hotel_id)
            .order_by(MenuCategory.sort_order, MenuCategory.id)
        ).all()
    )
    items = list(
        db.scalars(
            select(MenuItem)
            .join(MenuCategory, MenuCategory.id == MenuItem.category_id)
            .where(MenuCategory.hotel_id == hotel_id)
            .order_by(MenuItem.id)
        ).all()
    )
    return categories, items


def create_menu_category(db: Session, payload: MenuCategoryCreate) -> MenuCategory:
    cat = MenuCategory(
        hotel_id=payload.hotel_id,
        name=payload.name.strip(),
        sort_order=payload.sort_order,
        is_active=payload.is_active,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


def create_menu_item(db: Session, payload: MenuItemCreate) -> MenuItem:
    cat = db.scalar(select(MenuCategory).where(MenuCategory.id == payload.category_id))
    if not cat:
        raise NotFoundError("Menu category not found")
    item = MenuItem(
        category_id=payload.category_id,
        name=payload.name.strip(),
        description=payload.description,
        price=to_decimal(payload.price),
        is_available=payload.is_available,
        image_url=payload.image_url,
        dietary_tags=payload.dietary_tags,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_menu_item(db: Session, item_id: int, payload: MenuItemUpdate) -> MenuItem:
    item = db.scalar(select(MenuItem).where(MenuItem.id == item_id))
    if not item:
        raise NotFoundError("Menu item not found")
    updates = payload.model_dump(exclude_unset=True)
    if "price" in updates and updates["price"] is not None:
        updates["price"] = to_decimal(updates["price"])
    for field, value in updates.items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


def create_food_order(db: Session, payload: FoodOrderCreate, actor: User) -> FoodOrder:
    item_ids = [i.menu_item_id for i in payload.items]
    menu_items = {
        m.id: m
        for m in db.scalars(select(MenuItem).where(MenuItem.id.in_(item_ids))).all()
    }
    if len(menu_items) != len(set(item_ids)):
        raise NotFoundError("One or more menu items not found")

    guest_id = payload.guest_id
    room_id = payload.room_id
    booking_id = payload.booking_id
    staff_roles = {
        RoleName.SUPER_ADMIN.value,
        RoleName.HOTEL_MANAGER.value,
        RoleName.RECEPTIONIST.value,
        RoleName.RESTAURANT.value,
    }
    is_customer_actor = (RoleName.CUSTOMER.value in actor.role_names) and not (
        set(actor.role_names) & staff_roles
    )
    if guest_id is None and RoleName.CUSTOMER.value in actor.role_names:
        guest_id = get_or_create_guest_for_user(db, actor).id

    if is_customer_actor and booking_id is None and payload.order_type != OrderType.TAKEAWAY and guest_id is not None:
        active_stay = db.scalar(
            select(Booking)
            .where(
                Booking.guest_id == guest_id,
                Booking.booking_status.in_([BookingStatus.CHECKED_IN.value, BookingStatus.CONFIRMED.value]),
            )
            .order_by(Booking.id.desc())
        )
        if active_stay:
            booking_id = active_stay.id

    if payload.order_type == OrderType.ROOM_SERVICE:
        if booking_id is None and room_id is None:
            raise ValidationDomainError("Room service orders require a room_id or booking_id")

    linked_booking: Optional[Booking] = None
    if booking_id is not None:
        linked_booking = db.scalar(
            select(Booking)
            .options(selectinload(Booking.booking_rooms), selectinload(Booking.guest))
            .where(Booking.id == booking_id)
        )
        if not linked_booking:
            raise NotFoundError("Linked booking not found")
        if is_customer_actor and guest_id is not None and linked_booking.guest_id != guest_id:
            raise ForbiddenError("You can only link dining orders to your own booking")
        if room_id is None and linked_booking.booking_rooms:
            room_id = linked_booking.booking_rooms[0].room_id

    hotel = get_or_create_default_hotel(db, 1)
    subtotal = ZERO
    order_items: list[FoodOrderItem] = []

    for line in payload.items:
        m_item = menu_items[line.menu_item_id]
        if not m_item.is_available:
            raise ConflictError(f"Menu item '{m_item.name}' is currently unavailable")
        unit_price = to_decimal(m_item.price)
        line_total = round_money(unit_price * line.quantity)
        subtotal = round_money(subtotal + line_total)
        order_items.append(
            FoodOrderItem(
                menu_item_id=m_item.id,
                item_name_snapshot=m_item.name,
                quantity=line.quantity,
                unit_price=unit_price,
                line_total=line_total,
                special_instructions=line.special_instructions,
            )
        )

    tax_total = percent_of(subtotal, to_decimal(hotel.tax_rate))
    order = FoodOrder(
        order_number=generate_order_number(),
        guest_id=guest_id,
        room_id=room_id,
        booking_id=booking_id,
        order_type=payload.order_type.value,
        order_status=OrderStatus.PLACED.value,
        subtotal=subtotal,
        tax_total=tax_total,
        created_by=actor.id,
    )
    order.items = order_items
    db.add(order)
    db.flush()

    summary_items = ", ".join(f"{it.quantity}x {it.item_name_snapshot}" for it in order_items)
    grand_order_total = round_money(subtotal + tax_total)

    if (
        is_customer_actor
        and linked_booking is not None
        and linked_booking.booking_status != BookingStatus.CANCELLED.value
    ):
        folio = get_or_create_folio_for_booking(db, linked_booking)
        item_type = (
            FolioItemType.ROOM_SERVICE.value
            if order.order_type == OrderType.ROOM_SERVICE.value
            else FolioItemType.RESTAURANT.value
        )
        add_folio_item(
            db,
            folio_id=folio.id,
            item_type=item_type,
            description=f"Restaurant Order {order.order_number} ({summary_items})",
            quantity=Decimal("1.00"),
            unit_price=subtotal,
            tax_amount=tax_total,
            source_reference=f"food_order:{order.id}",
            actor_id=actor.id,
            allow_reopen=True,
            commit=False,
        )
        order.posted_to_folio = True
        issue_invoice_for_folio(db, folio.id, actor_id=actor.id, commit=False)

    notify_roles(
        db,
        [
            RoleName.SUPER_ADMIN.value,
            RoleName.HOTEL_MANAGER.value,
            RoleName.RECEPTIONIST.value,
            RoleName.RESTAURANT.value,
        ],
        title=f"New Restaurant Order {order.order_number}",
        message=(
            f"{actor.full_name} placed a {order.order_type.replace('_', ' ')} order "
            f"({summary_items}) • Total USD {grand_order_total}"
        ),
        metadata={
            "order_id": order.id,
            "order_number": order.order_number,
            "booking_id": order.booking_id,
            "room_id": order.room_id,
        },
        exclude_user_id=actor.id,
    )
    db.commit()
    return db.scalar(
        select(FoodOrder).options(selectinload(FoodOrder.items)).where(FoodOrder.id == order.id)
    ) or order


def list_food_orders(
    db: Session,
    *,
    status_filter: Optional[str] = None,
    order_type: Optional[str] = None,
    guest_id: Optional[int] = None,
) -> list[FoodOrder]:
    stmt = select(FoodOrder).options(selectinload(FoodOrder.items))
    if status_filter:
        stmt = stmt.where(FoodOrder.order_status == status_filter)
    if order_type:
        stmt = stmt.where(FoodOrder.order_type == order_type)
    if guest_id is not None:
        stmt = stmt.where(FoodOrder.guest_id == guest_id)
    return list(db.scalars(stmt.order_by(FoodOrder.id.desc())).all())


def update_food_order_status(
    db: Session,
    order_id: int,
    new_status: OrderStatus,
    actor: User,
) -> FoodOrder:
    order = db.scalar(
        select(FoodOrder).options(selectinload(FoodOrder.items)).where(FoodOrder.id == order_id)
    )
    if not order:
        raise NotFoundError("Food order not found")
    old_status = order.order_status
    order.order_status = new_status.value
    record_audit_log(
        db,
        user_id=actor.id,
        action="restaurant.order_status_updated",
        entity_type="food_order",
        entity_id=order.id,
        before_data={"order_status": old_status},
        after_data={"order_status": new_status.value},
    )
    db.commit()
    db.refresh(order)
    return order


def post_order_to_guest_folio(
    db: Session,
    order_id: int,
    actor: User,
    booking_id: Optional[int] = None,
) -> FoodOrder:
    order = db.scalar(
        select(FoodOrder).options(selectinload(FoodOrder.items)).where(FoodOrder.id == order_id)
    )
    if not order:
        raise NotFoundError("Food order not found")
    if order.posted_to_folio:
        raise ConflictError("Order has already been posted to guest folio")
    if order.order_status == OrderStatus.CANCELLED.value:
        raise ConflictError("Cancelled order cannot be posted to folio")

    target_booking_id = booking_id or order.booking_id
    if target_booking_id is None:
        raise ValidationDomainError("Order is not linked to a booking")

    booking = db.scalar(select(Booking).where(Booking.id == target_booking_id))
    if not booking or booking.booking_status != BookingStatus.CHECKED_IN.value:
        raise ConflictError("Charges can only be posted to an active checked-in booking folio")

    folio = get_or_create_folio_for_booking(db, booking)
    item_type = (
        FolioItemType.ROOM_SERVICE.value
        if order.order_type == OrderType.ROOM_SERVICE.value
        else FolioItemType.RESTAURANT.value
    )
    add_folio_item(
        db,
        folio_id=folio.id,
        item_type=item_type,
        description=f"Restaurant Order {order.order_number}",
        quantity=Decimal("1.00"),
        unit_price=to_decimal(order.subtotal),
        tax_amount=to_decimal(order.tax_total),
        source_reference=f"food_order:{order.id}",
        actor_id=actor.id,
        commit=False,
    )
    order.booking_id = booking.id
    order.posted_to_folio = True
    db.commit()
    db.refresh(order)
    return order
