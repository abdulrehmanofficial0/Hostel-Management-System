from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.modules import (
    attendance,
    bookings,
    checkin_checkout,
    complaints,
    employees,
    guests,
    hotels,
    housekeeping,
    inventory,
    invoices,
    maintenance,
    notifications,
    payments,
    refunds,
    reports,
    restaurant,
    reviews,
    room_types,
    rooms,
    suppliers,
    users,
)
from app.api.v1.roles import (
    accountant_router,
    admin_router,
    customer_router,
    housekeeping_router,
    maintenance_router,
    manager_router,
    receptionist_router,
    restaurant_router,
)


api_router = APIRouter()

# Authentication
api_router.include_router(auth_router.router, prefix="/auth", tags=["Auth"])

# Role-based routers (required separation per role namespace)
api_router.include_router(admin_router.router, prefix="/admin", tags=["Role: Admin"])
api_router.include_router(manager_router.router, prefix="/manager", tags=["Role: Manager"])
api_router.include_router(
    receptionist_router.router, prefix="/receptionist", tags=["Role: Receptionist"]
)
api_router.include_router(customer_router.router, prefix="/customer", tags=["Role: Customer"])
api_router.include_router(
    housekeeping_router.router, prefix="/housekeeping", tags=["Role: Housekeeping"]
)
api_router.include_router(
    restaurant_router.router, prefix="/restaurant", tags=["Role: Restaurant"]
)
api_router.include_router(
    accountant_router.router, prefix="/accountant", tags=["Role: Accountant"]
)
api_router.include_router(
    maintenance_router.router, prefix="/maintenance", tags=["Role: Maintenance"]
)

# Shared domain module routers (granular permission & ownership protected)
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(hotels.router, prefix="/hotels", tags=["Hotels"])
api_router.include_router(room_types.router, prefix="/room-types", tags=["Room Types"])
api_router.include_router(rooms.router, prefix="/rooms", tags=["Rooms"])
api_router.include_router(guests.router, prefix="/guests", tags=["Guests"])
api_router.include_router(bookings.router, prefix="/bookings", tags=["Bookings"])
api_router.include_router(
    checkin_checkout.router, prefix="/stays", tags=["Check-in & Check-out"]
)
api_router.include_router(invoices.router, prefix="/invoices", tags=["Invoices & Folios"])
api_router.include_router(payments.router, prefix="/payments", tags=["Payments"])
api_router.include_router(refunds.router, prefix="/refunds", tags=["Refunds"])
api_router.include_router(
    housekeeping.router, prefix="/ops/housekeeping", tags=["Housekeeping"]
)
api_router.include_router(
    maintenance.router, prefix="/ops/maintenance", tags=["Maintenance"]
)
api_router.include_router(restaurant.router, prefix="/dining", tags=["Restaurant & Dining"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["Inventory"])
api_router.include_router(suppliers.router, prefix="/suppliers", tags=["Suppliers & POs"])
api_router.include_router(employees.router, prefix="/employees", tags=["Staff & Shifts"])
api_router.include_router(attendance.router, prefix="/attendance", tags=["Attendance"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(reviews.router, prefix="/reviews", tags=["Reviews"])
api_router.include_router(complaints.router, prefix="/complaints", tags=["Complaints"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports & KPIs"])
