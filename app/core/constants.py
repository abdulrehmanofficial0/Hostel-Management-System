from enum import Enum


class RoleName(str, Enum):
    SUPER_ADMIN = "super_admin"
    HOTEL_MANAGER = "hotel_manager"
    RECEPTIONIST = "receptionist"
    CUSTOMER = "customer"
    HOUSEKEEPING = "housekeeping"
    RESTAURANT = "restaurant"
    ACCOUNTANT = "accountant"
    MAINTENANCE = "maintenance"


class RoomOperationalStatus(str, Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    DIRTY = "dirty"
    CLEANING = "cleaning"
    MAINTENANCE = "maintenance"
    OUT_OF_SERVICE = "out_of_service"


class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"
    REJECTED = "rejected"


INVENTORY_BLOCKING_BOOKING_STATUSES = (
    BookingStatus.PENDING.value,
    BookingStatus.CONFIRMED.value,
    BookingStatus.CHECKED_IN.value,
)

NON_BLOCKING_ROOM_STATUSES_FOR_FUTURE_AVAILABILITY = (
    RoomOperationalStatus.AVAILABLE.value,
    RoomOperationalStatus.OCCUPIED.value,
    RoomOperationalStatus.DIRTY.value,
    RoomOperationalStatus.CLEANING.value,
)

UNSELLABLE_ROOM_STATUSES = (
    RoomOperationalStatus.MAINTENANCE.value,
    RoomOperationalStatus.OUT_OF_SERVICE.value,
)


class BookingSource(str, Enum):
    ONLINE = "online"
    WALK_IN = "walk_in"
    PHONE = "phone"
    CORPORATE = "corporate"


class FolioStatus(str, Enum):
    OPEN = "open"
    SETTLED = "settled"
    CLOSED = "closed"
    VOID = "void"


class FolioItemType(str, Enum):
    ROOM_CHARGE = "room_charge"
    RESTAURANT = "restaurant"
    ROOM_SERVICE = "room_service"
    EXTRA_SERVICE = "extra_service"
    TAX = "tax"
    DISCOUNT = "discount"
    FEE = "fee"
    ADJUSTMENT = "adjustment"


class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    VOID = "void"
    REFUNDED = "refunded"


class PaymentMethod(str, Enum):
    CASH = "cash"
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"
    ONLINE = "online"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class RefundStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PROCESSED = "processed"


class HousekeepingTaskType(str, Enum):
    CHECKOUT_CLEANING = "checkout_cleaning"
    STAYOVER_SERVICE = "stayover_service"
    DEEP_CLEANING = "deep_cleaning"
    INSPECTION_REWORK = "inspection_rework"


class HousekeepingTaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    INSPECTION_FAILED = "inspection_failed"
    VERIFIED = "verified"


class InspectionStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"


class MaintenanceRequestStatus(str, Enum):
    OPEN = "open"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CLOSED = "closed"
    REJECTED = "rejected"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class OrderType(str, Enum):
    DINE_IN = "dine_in"
    TAKEAWAY = "takeaway"
    ROOM_SERVICE = "room_service"


class OrderStatus(str, Enum):
    PLACED = "placed"
    ACCEPTED = "accepted"
    PREPARING = "preparing"
    READY = "ready"
    OUT_FOR_DELIVERY = "out_for_delivery"
    SERVED = "served"
    CANCELLED = "cancelled"


class StockMovementType(str, Enum):
    RECEIPT = "receipt"
    ISSUE = "issue"
    ADJUSTMENT_IN = "adjustment_in"
    ADJUSTMENT_OUT = "adjustment_out"
    WASTE = "waste"
    RETURN = "return"


class PurchaseOrderStatus(str, Enum):
    DRAFT = "draft"
    ORDERED = "ordered"
    PARTIALLY_RECEIVED = "partially_received"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class EmploymentStatus(str, Enum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class ShiftStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    LATE = "late"
    ABSENT = "absent"
    HALF_DAY = "half_day"
    ON_LEAVE = "on_leave"


class NotificationChannel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    SMS = "sms"


class NotificationStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    READ = "read"


class ModerationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ComplaintStatus(str, Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    CLOSED = "closed"
