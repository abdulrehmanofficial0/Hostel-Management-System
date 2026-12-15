from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.core.constants import (
    BookingSource,
    BookingStatus,
    Priority,
    RoleName,
    RoomOperationalStatus,
)
from app.core.database import SessionLocal
from app.core.security import hash_password
import app.models  # noqa: F401
from app.models.amenity import Amenity
from app.models.booking import (
    Booking,
    BookingGuest,
    BookingRoom,
    BookingStatusHistory,
    CancellationPolicy,
)
from app.models.employee import Department, Employee
from app.models.guest import Guest
from app.models.inventory import InventoryItem
from app.models.restaurant import MenuCategory, MenuItem
from app.models.role import Role
from app.models.room import Room
from app.models.room_type import RatePlan, RoomImage, RoomType
from app.models.supplier import Supplier
from app.models.user import User
from app.services.hotel_service import get_or_create_default_hotel
from app.utils.reference_generator import generate_booking_reference
from scripts.seed_roles_permissions import seed_roles_and_permissions


DEMO_ACCOUNTS = [
    ("Super Admin", "admin@hotelxpro.local", "Admin@12345", RoleName.SUPER_ADMIN.value),
    ("Hotel Manager", "manager@hotelxpro.local", "Manager@12345", RoleName.HOTEL_MANAGER.value),
    ("Front Desk Receptionist", "reception@hotelxpro.local", "Reception@12345", RoleName.RECEPTIONIST.value),
    ("Amina Khan (Guest)", "guest@hotelxpro.local", "Guest@12345", RoleName.CUSTOMER.value),
    ("Housekeeping Lead", "housekeeping@hotelxpro.local", "Housekeeping@12345", RoleName.HOUSEKEEPING.value),
    ("Chef & Dining Staff", "restaurant@hotelxpro.local", "Restaurant@12345", RoleName.RESTAURANT.value),
    ("Chief Accountant", "accountant@hotelxpro.local", "Accountant@12345", RoleName.ACCOUNTANT.value),
    ("Maintenance Engineer", "maintenance@hotelxpro.local", "Maintenance@12345", RoleName.MAINTENANCE.value),
]


def seed_all_demo_data() -> None:
    db = SessionLocal()
    try:
        roles = seed_roles_and_permissions(db)
        hotel = get_or_create_default_hotel(db, 1)

        if not db.scalar(select(CancellationPolicy).where(CancellationPolicy.hotel_id == hotel.id)):
            db.add(
                CancellationPolicy(
                    hotel_id=hotel.id,
                    name="Standard 24-Hour Policy",
                    policy_rules={"free_cancel_hours_before_checkin": 24, "late_fee_percent": "20.00"},
                    is_active=True,
                )
            )

        # Users for all 8 roles (dev-only demo accounts)
        users_by_role: dict[str, User] = {}
        for full_name, email, raw_pw, role_name in DEMO_ACCOUNTS:
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                user = User(
                    full_name=full_name,
                    email=email,
                    phone="+1-555-0199",
                    password_hash=hash_password(raw_pw),
                    is_active=True,
                )
                user.roles = [roles[role_name]]
                db.add(user)
                db.flush()
            users_by_role[role_name] = user

        # Guest profile for demo customer
        guest_user = users_by_role[RoleName.CUSTOMER.value]
        guest = db.scalar(select(Guest).where(Guest.user_id == guest_user.id))
        if not guest:
            guest = Guest(
                user_id=guest_user.id,
                first_name="Amina",
                last_name="Khan",
                email=guest_user.email,
                phone="+1-555-0123",
                preferences={"smoking_preference": "non_smoking", "pillow_preference": "soft"},
            )
            db.add(guest)
            db.flush()

        # Amenities
        amenity_specs = [
            ("High-Speed Wi-Fi", "Complimentary fiber wireless internet"),
            ("Smart TV", "55-inch 4K television with casting"),
            ("Air Conditioning", "Individual climate control"),
            ("Mini Bar", "Stocked refreshment bar"),
            ("Ocean / City Balcony", "Private furnished balcony"),
            ("Workspace Desk", "Ergonomic desk and reading lamp"),
        ]
        amenities: list[Amenity] = []
        for a_name, a_desc in amenity_specs:
            am = db.scalar(select(Amenity).where(Amenity.name == a_name))
            if not am:
                am = Amenity(name=a_name, description=a_desc)
                db.add(am)
                db.flush()
            amenities.append(am)

        # Room Types & Rooms
        if not db.scalar(select(RoomType).where(RoomType.hotel_id == hotel.id)):
            rt_specs = [
                ("Single", "Cozy single room for solo travelers", 1, 0, Decimal("85.00"), ["101", "102"]),
                ("Double", "Comfortable queen room for couples", 2, 1, Decimal("130.00"), ["103", "104", "201"]),
                ("Deluxe", "Spacious deluxe king room with city view", 2, 2, Decimal("185.00"), ["202", "203", "204"]),
                ("Suite", "Executive suite with lounge & balcony", 3, 2, Decimal("290.00"), ["301", "302"]),
                ("Family", "Two-bed family connecting suite", 4, 3, Decimal("340.00"), ["303", "304"]),
            ]
            for idx, (rt_name, rt_desc, m_ad, m_ch, price, room_nums) in enumerate(rt_specs, start=1):
                rt = RoomType(
                    hotel_id=hotel.id,
                    name=rt_name,
                    description=rt_desc,
                    max_adults=m_ad,
                    max_children=m_ch,
                    base_price=price,
                    is_active=True,
                )
                rt.amenities = amenities[: min(len(amenities), idx + 2)]
                db.add(rt)
                db.flush()
                db.add(
                    RoomImage(
                        room_type_id=rt.id,
                        image_url=f"https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=900&q=80&sig={idx}",
                        alt_text=f"{rt_name} Room",
                        sort_order=1,
                    )
                )
                db.add(
                    RatePlan(
                        hotel_id=hotel.id,
                        room_type_id=rt.id,
                        name="Standard Flexible",
                        nightly_price=price,
                        is_active=True,
                    )
                )
                for r_idx, r_num in enumerate(room_nums):
                    status = (
                        RoomOperationalStatus.DIRTY.value
                        if r_num == "204"
                        else (
                            RoomOperationalStatus.MAINTENANCE.value
                            if r_num == "304"
                            else RoomOperationalStatus.AVAILABLE.value
                        )
                    )
                    db.add(
                        Room(
                            hotel_id=hotel.id,
                            room_type_id=rt.id,
                            room_number=r_num,
                            floor_number=int(r_num[0]),
                            operational_status=status,
                        )
                    )

        # Departments & Employees
        if not db.scalar(select(Department).where(Department.hotel_id == hotel.id)):
            for d_name, role_key, title in [
                ("Front Office", RoleName.RECEPTIONIST.value, "Front Desk Executive"),
                ("Housekeeping", RoleName.HOUSEKEEPING.value, "Room Attendant Lead"),
                ("Food & Beverage", RoleName.RESTAURANT.value, "Sous Chef"),
                ("Finance", RoleName.ACCOUNTANT.value, "Senior Accountant"),
                ("Engineering", RoleName.MAINTENANCE.value, "Facility Technician"),
            ]:
                dept = Department(hotel_id=hotel.id, name=d_name)
                db.add(dept)
                db.flush()
                db.add(
                    Employee(
                        user_id=users_by_role[role_key].id,
                        department_id=dept.id,
                        job_title=title,
                        hire_date=date.today() - timedelta(days=180),
                    )
                )

        # Restaurant Menu
        if not db.scalar(select(MenuCategory).where(MenuCategory.hotel_id == hotel.id)):
            cat_b = MenuCategory(hotel_id=hotel.id, name="Breakfast & Bakery", sort_order=1)
            cat_m = MenuCategory(hotel_id=hotel.id, name="Main Course", sort_order=2)
            cat_d = MenuCategory(hotel_id=hotel.id, name="Beverages", sort_order=3)
            db.add_all([cat_b, cat_m, cat_d])
            db.flush()
            db.add_all(
                [
                    MenuItem(category_id=cat_b.id, name="Continental Breakfast Platter", price=Decimal("18.50")),
                    MenuItem(category_id=cat_b.id, name="Avocado Poached Eggs", price=Decimal("14.00")),
                    MenuItem(category_id=cat_m.id, name="Grilled Herb Salmon", price=Decimal("32.00")),
                    MenuItem(category_id=cat_m.id, name="Club Sandwich & Fries", price=Decimal("16.50")),
                    MenuItem(category_id=cat_d.id, name="Fresh Orange Juice", price=Decimal("6.50")),
                    MenuItem(category_id=cat_d.id, name="Artisan Cappuccino", price=Decimal("5.50")),
                ]
            )

        # Suppliers & Inventory
        if not db.scalar(select(Supplier).where(Supplier.hotel_id == hotel.id)):
            sup = Supplier(
                hotel_id=hotel.id,
                name="Metro Hospitality Supplies",
                contact_person="Tariq Mahmood",
                email="orders@metrosupplies.local",
                phone="+1-555-0888",
            )
            db.add(sup)
            db.flush()
            db.add_all(
                [
                    InventoryItem(
                        hotel_id=hotel.id,
                        supplier_id=sup.id,
                        name="Egyptian Cotton Bath Towels",
                        sku="HK-TOWEL-001",
                        unit="pcs",
                        quantity_on_hand=Decimal("120.000"),
                        reorder_level=Decimal("30.000"),
                        unit_cost=Decimal("12.00"),
                    ),
                    InventoryItem(
                        hotel_id=hotel.id,
                        supplier_id=sup.id,
                        name="Arabica Espresso Beans",
                        sku="FB-COFFEE-002",
                        unit="kg",
                        quantity_on_hand=Decimal("8.000"),
                        reorder_level=Decimal("10.000"),
                        unit_cost=Decimal("24.00"),
                    ),
                ]
            )

        # Sample upcoming confirmed booking
        if not db.scalar(select(Booking)):
            first_room = db.scalar(select(Room).where(Room.room_number == "202"))
            if first_room:
                ci = date.today() + timedelta(days=1)
                co = date.today() + timedelta(days=3)
                sub = Decimal("370.00")
                tax = Decimal("37.00")
                booking = Booking(
                    hotel_id=hotel.id,
                    booking_reference=generate_booking_reference(),
                    guest_id=guest.id,
                    created_by=guest_user.id,
                    check_in_date=ci,
                    check_out_date=co,
                    adults=2,
                    children=0,
                    booking_status=BookingStatus.CONFIRMED.value,
                    source=BookingSource.ONLINE.value,
                    subtotal=sub,
                    tax_total=tax,
                    discount_total=Decimal("0.00"),
                    grand_total=sub + tax,
                )
                db.add(booking)
                db.flush()
                db.add(
                    BookingRoom(
                        booking_id=booking.id,
                        room_id=first_room.id,
                        adults=2,
                        children=0,
                        nightly_rate=Decimal("185.00"),
                        line_total=sub,
                    )
                )
                db.add(BookingGuest(booking_id=booking.id, guest_id=guest.id, is_primary=True))
                db.add(
                    BookingStatusHistory(
                        booking_id=booking.id,
                        old_status=None,
                        new_status=BookingStatus.CONFIRMED.value,
                        changed_by=guest_user.id,
                        reason="Demo confirmed booking",
                    )
                )

        db.commit()
        print("HotelX Pro demo dataset seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_all_demo_data()
