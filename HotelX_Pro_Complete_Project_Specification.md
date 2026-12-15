# HotelX Pro --- Smart Hotel Management System

## Complete Project Specification, Architecture & Development Blueprint

**Backend:** FastAPI\
**Database:** MySQL\
**ORM:** SQLAlchemy 2.0\
**Frontend:** HTML, CSS, JavaScript, Tailwind CSS\
**Authentication:** OAuth2 Password Flow + JWT\
**Migrations:** Alembic\
**API Testing:** Postman + Swagger UI\
**Project Level:** Advanced university-level project, designed with a
path to enterprise expansion\
**Initial Deployment Scope:** One hotel (architecture can be extended to
multiple branches)

------------------------------------------------------------------------

# 1. Project Overview

HotelX Pro is a web-based hotel operations and reservation management
platform. It centralizes hotel room inventory, reservations, guest
records, check-in/check-out, billing, payments, housekeeping, restaurant
orders, staff operations, inventory, maintenance, notifications and
management reports.

The project is not intended to be a collection of disconnected CRUD
screens. Each module must follow business rules and communicate through
service-layer functions.

## 1.1 Main objectives

-   Digitize hotel front-desk and back-office operations.
-   Allow guests to search rooms and request reservations online.
-   Prevent overlapping reservations and double-booking.
-   Give each staff role access only to its own authorized operations.
-   Track room status separately from reservation status.
-   Generate itemized invoices and payment records.
-   Coordinate housekeeping, restaurant and maintenance workflows.
-   Provide management with reliable operational and financial reports.
-   Maintain an audit trail for important actions.

## 1.2 Project boundaries

The first release targets one hotel. Keep a `hotel_id` on hotel-owned
records where practical so the system can later support multiple
branches. Multi-tenant SaaS billing, channel-manager integrations and
complex hotel chains are future extensions, not required for the first
working version.

------------------------------------------------------------------------

# 2. User Roles and Permissions

Use role-based access control (RBAC). A user can have one or more roles
if the business rules allow it, but every endpoint must enforce
permissions on the server. Hiding a button in the frontend is not
authorization.

## 2.1 Super Admin

Responsibilities: - View the complete hotel dashboard. - Create, update,
deactivate and manage staff accounts. - Assign roles and permissions. -
Configure hotel profile, policies, taxes and service charges. - Manage
room types, rooms, amenities and pricing rules. - View all bookings,
guests, payments and reports. - Review audit logs and system activity. -
Configure notification templates and application settings.

## 2.2 Hotel Manager

Responsibilities: - View hotel-wide operational dashboard. - Monitor
occupancy, arrivals, departures and room readiness. - Approve selected
discounts, refunds or adjustments according to policy. - Review staff
performance, housekeeping delays and maintenance issues. - View
operational and financial reports. - Manage day-to-day hotel settings
within assigned permissions.

## 2.3 Receptionist / Front Desk

Responsibilities: - Register walk-in guests. - Search guest profiles. -
Create, modify and cancel reservations subject to policy. - Assign
available rooms. - Perform check-in and check-out. - Add authorized
extra charges. - Generate invoices and record permitted payment
methods. - View arrival, departure and in-house guest lists.

## 2.4 Customer / Guest

Responsibilities: - Register, sign in and manage profile. - Search rooms
by dates, capacity and room type. - View room details, amenities, photos
and prices. - Create reservations and view booking status. - View
invoices and payment history. - Request cancellation according to
policy. - Submit reviews, complaints and service requests. - Place
room-service orders where enabled.

## 2.5 Housekeeping Staff

Responsibilities: - View assigned cleaning tasks. - See room number,
task priority and required completion time. - Update task status:
pending, in progress, completed or blocked. - Report lost property,
damage or maintenance needs. - Mark a room as cleaned and ready for
inspection. - View only the guest information necessary to perform the
task.

## 2.6 Restaurant Staff

Responsibilities: - View menu items and availability. - Create and
update restaurant orders. - Process dine-in, takeaway and room-service
orders. - Update order preparation and delivery statuses. - Add approved
room charges to a guest folio. - View relevant order history.

## 2.7 Accountant

Responsibilities: - View invoices, payments, refunds and expenses. -
Reconcile payment records. - Record authorized expenses. - Generate
daily, monthly and custom-period financial reports. - Export reports. -
Avoid changing reservation or room operational data unless explicitly
granted permission.

## 2.8 Maintenance Staff

Responsibilities: - View assigned maintenance requests. - Update
diagnosis, priority and progress. - Add work notes and parts used. -
Mark work complete for inspection. - Flag rooms that must remain out of
service.

## 2.9 Role access matrix

  -------------------------------------------------------------------------------------------------------------------------
  Module / Action    Super   Manager       Receptionist   Guest      Housekeeping   Restaurant   Accountant   Maintenance
                     Admin                                                                                    
  ------------------ ------- ------------- -------------- ---------- -------------- ------------ ------------ -------------
  User and role      Full    Limited       No             Own        No             No           No           No
  management                                              profile                                             

  Hotel settings     Full    Limited       No             No         No             No           No           No

  Room catalogue     Full    Manage        View           View       Assigned rooms No           View         View

  Reservations       Full    View/manage   Manage         Own        No             Relevant     View         No
                                                          bookings                  orders                    

  Check-in/out       Full    View          Manage         No         No             No           View folio   No

  Housekeeping tasks Full    Monitor       Request        Request    Assigned tasks No           No           Report issue

  Restaurant orders  Full    Monitor       View           Own orders No             Manage       View charges No

  Payments/refunds   Full    Approve       Record         Own        No             Add approved Reconcile    No
                                           permitted      payments                  charges                   

  Expenses/reports   Full    View          No             No         No             No           Manage       No

  Maintenance        Full    Monitor       Create request Create     Report issue   Report issue View cost    Manage
                                                          request                                             assigned
  -------------------------------------------------------------------------------------------------------------------------

The matrix is a starting point. Implement granular permissions such as
`booking.create`, `booking.cancel`, `payment.refund`,
`room.status.update` and `report.finance.view`.

------------------------------------------------------------------------

# 3. Functional Modules

## 3.1 Authentication and Authorization

Features: - Guest and staff login. - Password hashing using Argon2 or
bcrypt. - Short-lived access JWT and refresh-token rotation. - Logout
and token revocation. - Forgot-password and reset-password workflow. -
Role and permission checks. - Account activation/deactivation. - Login
attempt throttling and audit logging.

Rules: - Never store plaintext passwords. - Never trust a role value
sent by the browser. - Load the authenticated user from a verified
token. - Check resource ownership for guest endpoints. - Keep secrets in
environment variables.

## 3.2 Hotel and Settings Management

Features: - Hotel profile, address and contact details. - Check-in and
check-out policy. - Currency, tax and service-charge settings. -
Cancellation policy. - Booking terms and privacy notice. - Public
contact and social links.

## 3.3 Room and Room-Type Management

Features: - Room types such as Single, Double, Deluxe, Suite and
Family. - Room number, floor, capacity and description. - Amenities and
room images. - Base nightly price and optional seasonal pricing. - Room
operational status: available, occupied, dirty, cleaning, maintenance,
out of service. - Room inspection and readiness tracking.

Important distinction: - **Reservation status** describes a booking. -
**Room operational status** describes the physical room. - A room can be
operationally clean but reserved for a future date. - Do not use one
status field to represent both concepts.

## 3.4 Availability and Reservation Management

Features: - Search available rooms for a date range. - Filter by room
type, capacity and price. - Calculate estimated total. - Create guest
reservation. - Support multiple rooms per reservation. - Support walk-in
booking by receptionist. - Reservation confirmation and reference
number. - Modify dates or room assignment with validation. -
Cancellation and refund policy. - Booking history and status timeline.

Suggested reservation statuses: - `pending` - `confirmed` -
`checked_in` - `checked_out` - `cancelled` - `no_show` - `rejected`

Availability rule: A room is unavailable when an active reservation
overlaps the requested date range. Use half-open date intervals:
`[check_in, check_out)`. Therefore, a guest checking out on 12 December
does not block a new guest checking in on 12 December.

Overlap condition:
`existing.check_in < requested.check_out AND existing.check_out > requested.check_in`

Run availability validation and reservation creation in a database
transaction. Use appropriate row locking or another concurrency-safe
strategy so two simultaneous requests cannot reserve the same room.

## 3.5 Guest Management

Features: - Guest profile and contact details. - Guest identity/document
metadata where legally required. - Guest preferences and notes with
restricted access. - Reservation history. - Guest folio and invoices. -
Complaints and reviews. - Emergency contact where appropriate.

Store only necessary personal information. Protect identity documents
and never expose them through public APIs.

## 3.6 Check-in and Check-out

Check-in workflow: 1. Receptionist opens a confirmed reservation. 2.
Verify guest identity according to hotel policy. 3. Confirm assigned
room is clean and ready. 4. Record check-in time and staff member. 5.
Mark reservation as checked in. 6. Mark room as occupied. 7. Create or
activate the guest folio.

Check-out workflow: 1. Retrieve the guest folio. 2. Add approved
outstanding charges. 3. Calculate balance and taxes. 4. Record payment
or outstanding balance according to policy. 5. Generate final invoice.
6. Record check-out time. 7. Mark reservation as checked out. 8. Mark
room as dirty/needs cleaning and create a housekeeping task.

## 3.7 Billing, Invoices and Payments

Features: - Itemized invoice. - Room-night charges. - Restaurant and
room-service charges. - Extra services and approved fees. - Tax and
discount calculation. - Partial and multiple payments. - Refund
records. - Payment status tracking. - Printable invoice.

Payment statuses: - `pending` - `authorized` - `paid` -
`partially_paid` - `failed` - `refunded` - `partially_refunded`

For the academic MVP, support cash and manually recorded card/bank
payments. For online payments, integrate a real payment provider only
after merchant account and sandbox credentials are available. Never
store raw card numbers or CVV.

## 3.8 Housekeeping

Features: - Automatic cleaning task after checkout. - Manual task
creation. - Assign staff member. - Priority and due time. - Task status
and notes. - Room inspection. - Report lost property or damage. -
Room-ready notification to reception.

## 3.9 Restaurant and Room Service

Features: - Menu categories and items. - Item price and availability. -
Dine-in, takeaway and room-service order types. - Order items and
quantities. - Kitchen preparation status. - Delivery status. - Add
approved room-service charges to guest folio. - Daily order and sales
reports.

Order statuses: - `placed` - `accepted` - `preparing` - `ready` -
`out_for_delivery` - `served` - `cancelled`

## 3.10 Inventory and Suppliers

Features: - Inventory item catalogue. - Unit and current stock. -
Supplier records. - Purchase orders. - Stock receipt. - Stock adjustment
with reason. - Low-stock threshold and alerts. - Stock movement history.

## 3.11 Staff, Departments and Attendance

Features: - Employee profile. - Department and job title. - Shift
schedule. - Attendance records. - Leave requests (optional extension). -
Staff task assignment. - Role assignment handled separately from
employee profile.

## 3.12 Maintenance

Features: - Maintenance request from staff or guest. - Category,
priority and description. - Room or asset reference. - Assignment to
maintenance employee. - Status tracking and work notes. - Parts and
costs used. - Completion and inspection. - Automatically block room
availability when the room is unsafe or out of service.

## 3.13 Notifications

Channels: - In-app notifications. - Email confirmation and reminders. -
Optional SMS/WhatsApp provider integration.

Events: - Booking created/confirmed/cancelled. - Payment received or
failed. - Upcoming check-in. - Checkout reminder. - Housekeeping task
assigned. - Maintenance request updated. - Room-service order status
changed.

Use background jobs for slow email/SMS delivery. A failed notification
must not silently undo a successfully committed booking.

## 3.14 Reviews and Complaints

Features: - Guest rating and review after completed stay. - Complaint
category and description. - Complaint status and staff response. -
Manager moderation. - Prevent duplicate reviews for the same completed
stay if required.

## 3.15 Dashboard and Reports

Manager dashboard: - Today's arrivals and departures. - Current in-house
guests. - Available, occupied, dirty and maintenance rooms. - Occupancy
rate. - Booking trends. - Revenue and expense summaries.

Accountant dashboard: - Payments collected. - Outstanding balances. -
Refunds. - Expenses. - Revenue by date range and payment method.

Reports: - Daily revenue. - Monthly revenue. - Occupancy by date. -
Average daily room rate (ADR). - Revenue per available room (RevPAR). -
Booking cancellation rate. - Room-type performance. - Restaurant
sales. - Housekeeping task completion. - Maintenance costs.

Define report formulas carefully: - Occupancy rate = occupied sellable
rooms / total sellable rooms × 100. - ADR = room revenue / rooms sold. -
RevPAR = room revenue / available sellable room-nights.

Exclude rooms marked out of service from the available sellable room
denominator according to the chosen reporting policy.

## 3.16 Optional Advanced Features

-   QR code for room-service requests.
-   Guest self-service check-in request.
-   AI FAQ assistant grounded in hotel policies and room data.
-   Dynamic pricing suggestions (manager approval required).
-   Forecasting occupancy from historical data.
-   Multi-language interface.
-   Multiple hotel branches.
-   External booking-channel integration.
-   WebSocket updates for front-desk room status.

These are extensions. Complete and test the core booking, payment,
check-in and checkout workflows first.

------------------------------------------------------------------------

# 4. Recommended Technology Architecture

## 4.1 Stack

  -----------------------------------------------------------------------
  Layer                   Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Frontend                HTML5, CSS3, JavaScript Browser interface

  UI styling              Tailwind CSS            Responsive components

  Backend                 FastAPI                 REST API

  Validation              Pydantic v2             Request/response
                                                  validation

  ORM                     SQLAlchemy 2.0          Database mapping and
                                                  queries

  Database                MySQL 8                 Persistent relational
                                                  data

  Migrations              Alembic                 Versioned schema
                                                  changes

  Authentication          JWT + OAuth2            Authentication

  Password hashing        Argon2/bcrypt           Secure password storage

  Background tasks        Celery + Redis          Email and scheduled
                          (optional)              jobs

  Testing                 Pytest + HTTPX          Automated tests

  API testing             Postman                 Manual API testing

  Server                  Uvicorn                 ASGI development server

  Production server       Uvicorn workers behind  Deployment
                          Nginx                   
  -----------------------------------------------------------------------

## 4.2 Architecture layers

Request flow:

`Browser → FastAPI Router → Dependency/Auth checks → Service Layer → SQLAlchemy ORM → MySQL`

Response flow:

`MySQL → ORM models → Service result → Pydantic response schema → JSON response → Browser`

Responsibilities: - **Router:** HTTP method, URL, dependency injection,
status code and response schema. - **Schema:** Validate incoming data
and shape outgoing data. - **Service:** Business rules and multi-step
operations. - **Model:** Database table mapping and relationships. -
**Repository (optional):** Reusable database query functions. -
**Core:** Configuration, database session, security and shared setup. -
**Dependencies:** Current user, role/permission checks and database
session.

Do not put all business logic in route functions. Do not return
SQLAlchemy model objects directly as public API responses.

------------------------------------------------------------------------

# 5. Complete Folder Structure

The following structure keeps role-specific routers separate, as
required. Domain routers are also separated because resources such as
rooms, bookings and payments are used by more than one role.

``` text
hotel_management_system/
│
├── app/
│   ├── main.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── security.py
│   │   ├── permissions.py
│   │   ├── logging_config.py
│   │   ├── exceptions.py
│   │   └── constants.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py
│   │       │
│   │       ├── auth/
│   │       │   ├── __init__.py
│   │       │   └── router.py
│   │       │
│   │       ├── roles/
│   │       │   ├── __init__.py
│   │       │   ├── admin_router.py
│   │       │   ├── manager_router.py
│   │       │   ├── receptionist_router.py
│   │       │   ├── customer_router.py
│   │       │   ├── housekeeping_router.py
│   │       │   ├── restaurant_router.py
│   │       │   ├── accountant_router.py
│   │       │   └── maintenance_router.py
│   │       │
│   │       └── modules/
│   │           ├── users.py
│   │           ├── hotels.py
│   │           ├── rooms.py
│   │           ├── room_types.py
│   │           ├── bookings.py
│   │           ├── guests.py
│   │           ├── checkin_checkout.py
│   │           ├── invoices.py
│   │           ├── payments.py
│   │           ├── refunds.py
│   │           ├── housekeeping.py
│   │           ├── restaurant.py
│   │           ├── inventory.py
│   │           ├── suppliers.py
│   │           ├── employees.py
│   │           ├── attendance.py
│   │           ├── maintenance.py
│   │           ├── notifications.py
│   │           ├── reviews.py
│   │           ├── complaints.py
│   │           └── reports.py
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── user.py
│   │   ├── role.py
│   │   ├── permission.py
│   │   ├── hotel.py
│   │   ├── room.py
│   │   ├── room_type.py
│   │   ├── amenity.py
│   │   ├── booking.py
│   │   ├── guest.py
│   │   ├── folio.py
│   │   ├── invoice.py
│   │   ├── payment.py
│   │   ├── housekeeping.py
│   │   ├── restaurant.py
│   │   ├── inventory.py
│   │   ├── supplier.py
│   │   ├── employee.py
│   │   ├── attendance.py
│   │   ├── maintenance.py
│   │   ├── notification.py
│   │   ├── review.py
│   │   ├── complaint.py
│   │   └── audit_log.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── hotel.py
│   │   ├── room.py
│   │   ├── booking.py
│   │   ├── guest.py
│   │   ├── checkin_checkout.py
│   │   ├── invoice.py
│   │   ├── payment.py
│   │   ├── housekeeping.py
│   │   ├── restaurant.py
│   │   ├── inventory.py
│   │   ├── employee.py
│   │   ├── maintenance.py
│   │   ├── notification.py
│   │   ├── review.py
│   │   └── report.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── room_service.py
│   │   ├── availability_service.py
│   │   ├── booking_service.py
│   │   ├── guest_service.py
│   │   ├── checkin_service.py
│   │   ├── checkout_service.py
│   │   ├── billing_service.py
│   │   ├── payment_service.py
│   │   ├── housekeeping_service.py
│   │   ├── restaurant_service.py
│   │   ├── inventory_service.py
│   │   ├── maintenance_service.py
│   │   ├── notification_service.py
│   │   └── report_service.py
│   │
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── user_repository.py
│   │   ├── room_repository.py
│   │   ├── booking_repository.py
│   │   ├── payment_repository.py
│   │   └── guest_repository.py
│   │
│   ├── dependencies/
│   │   ├── __init__.py
│   │   ├── authentication.py
│   │   ├── authorization.py
│   │   └── database.py
│   │
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── celery_app.py
│   │   ├── email_tasks.py
│   │   └── scheduled_tasks.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── manager/
│   │   ├── receptionist/
│   │   ├── customer/
│   │   ├── housekeeping/
│   │   ├── restaurant/
│   │   ├── accountant/
│   │   └── maintenance/
│   │
│   └── utils/
│       ├── date_time.py
│       ├── money.py
│       ├── reference_generator.py
│       └── validators.py
│
├── frontend/
│   ├── assets/
│   │   ├── css/
│   │   ├── js/
│   │   ├── images/
│   │   └── icons/
│   ├── pages/
│   │   ├── landing/
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── manager/
│   │   ├── receptionist/
│   │   ├── customer/
│   │   ├── housekeeping/
│   │   ├── restaurant/
│   │   ├── accountant/
│   │   └── maintenance/
│   └── components/
│       ├── navbar/
│       ├── sidebar/
│       ├── tables/
│       ├── forms/
│       ├── modals/
│       └── charts/
│
├── migrations/
│   ├── env.py
│   └── versions/
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_permissions.py
│   ├── test_rooms.py
│   ├── test_bookings.py
│   ├── test_checkin_checkout.py
│   ├── test_payments.py
│   └── test_housekeeping.py
│
├── scripts/
│   ├── create_admin.py
│   ├── seed_roles_permissions.py
│   └── seed_demo_data.py
│
├── docs/
│   ├── api_documentation.md
│   ├── database_schema.md
│   └── workflows.md
│
├── .env.example
├── .gitignore
├── alembic.ini
├── requirements.txt
├── README.md
└── run.py
```

## 5.1 Why both role routers and module routers?

Role routers provide role-specific entry points, for example: -
`/api/v1/admin/...` - `/api/v1/manager/...` -
`/api/v1/receptionist/...` - `/api/v1/customer/...` -
`/api/v1/housekeeping/...`

Module routers expose reusable domain operations, for example: -
`/api/v1/rooms/...` - `/api/v1/bookings/...` - `/api/v1/payments/...`

Role routers should call the same service functions as module routers.
Avoid duplicating booking or payment business logic in each role router.
Every route must still enforce its own permissions.

------------------------------------------------------------------------

# 6. Role-Based Router Responsibilities

  -----------------------------------------------------------------------
  Router file                         Example responsibilities
  ----------------------------------- -----------------------------------
  `admin_router.py`                   Staff, roles, permissions,
                                      settings, full oversight

  `manager_router.py`                 Operations overview, approvals,
                                      reports

  `receptionist_router.py`            Walk-in booking, guest
                                      registration, room assignment,
                                      check-in/out

  `customer_router.py`                Guest profile, room search, own
                                      reservations, own invoices, reviews

  `housekeeping_router.py`            Assigned tasks, cleaning status,
                                      room readiness

  `restaurant_router.py`              Menu operations, food orders,
                                      room-service order progress

  `accountant_router.py`              Financial reports, reconciliation,
                                      expenses, permitted refunds

  `maintenance_router.py`             Assigned maintenance jobs, work
                                      notes, completion
  -----------------------------------------------------------------------

## 6.1 Router inclusion example

In `app/api/v1/router.py`, create an `APIRouter` and include the role
and module routers with clear prefixes and tags. In `app/main.py`,
include the version router under `/api/v1`.

Illustrative pattern:

``` python
from fastapi import APIRouter

from app.api.v1.roles import (
    admin_router,
    manager_router,
    receptionist_router,
    customer_router,
    housekeeping_router,
    restaurant_router,
    accountant_router,
    maintenance_router,
)

api_router = APIRouter()

api_router.include_router(admin_router.router, prefix="/admin", tags=["Admin"])
api_router.include_router(manager_router.router, prefix="/manager", tags=["Manager"])
api_router.include_router(receptionist_router.router, prefix="/receptionist", tags=["Receptionist"])
api_router.include_router(customer_router.router, prefix="/customer", tags=["Customer"])
api_router.include_router(housekeeping_router.router, prefix="/housekeeping", tags=["Housekeeping"])
api_router.include_router(restaurant_router.router, prefix="/restaurant", tags=["Restaurant"])
api_router.include_router(accountant_router.router, prefix="/accountant", tags=["Accountant"])
api_router.include_router(maintenance_router.router, prefix="/maintenance", tags=["Maintenance"])
```

Each role router file should export its own `router = APIRouter()`.
Shared domain routers can also be included in the version router,
protected by fine-grained permissions.

------------------------------------------------------------------------

# 7. Database Design --- 45 Suggested Tables

Use InnoDB, foreign keys, indexes and appropriate unique constraints.
Use `DECIMAL` for monetary values, not floating-point types. Use UTC
timestamps in storage and convert to the hotel's local timezone for
display.

The following is the proposed table catalogue. Column lists are core
fields, not an instruction to omit standard timestamps or audit fields
where needed.

## 7.1 Authentication and access control

### 1. `users`

-   `id` BIGINT PK
-   `full_name` VARCHAR(150)
-   `email` VARCHAR(255) UNIQUE
-   `phone` VARCHAR(30) NULL
-   `password_hash` VARCHAR(255)
-   `is_active` BOOLEAN
-   `email_verified_at` DATETIME NULL
-   `last_login_at` DATETIME NULL
-   `created_at`, `updated_at`

### 2. `roles`

-   `id` BIGINT PK
-   `name` VARCHAR(80) UNIQUE
-   `description` VARCHAR(255) NULL

### 3. `permissions`

-   `id` BIGINT PK
-   `code` VARCHAR(120) UNIQUE
-   `description` VARCHAR(255) NULL

### 4. `user_roles`

-   `user_id` BIGINT PK, FK → users.id
-   `role_id` BIGINT PK, FK → roles.id

### 5. `role_permissions`

-   `role_id` BIGINT PK, FK → roles.id
-   `permission_id` BIGINT PK, FK → permissions.id

## 7.2 Hotel and room inventory

### 6. `hotels`

-   `id` BIGINT PK
-   `name` VARCHAR(180)
-   `email` VARCHAR(255)
-   `phone` VARCHAR(30)
-   `address` TEXT
-   `timezone` VARCHAR(80)
-   `currency_code` CHAR(3)
-   `check_in_time` TIME
-   `check_out_time` TIME
-   `settings` JSON NULL

### 7. `room_types`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `name` VARCHAR(100)
-   `description` TEXT
-   `max_adults` INT
-   `max_children` INT
-   `base_price` DECIMAL(12,2)
-   `is_active` BOOLEAN

### 8. `rooms`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `room_type_id` BIGINT FK → room_types.id
-   `room_number` VARCHAR(20)
-   `floor_number` INT
-   `operational_status` VARCHAR(30)
-   `capacity_override` INT NULL
-   `notes` TEXT NULL
-   Unique: `(hotel_id, room_number)`

### 9. `amenities`

-   `id` BIGINT PK
-   `name` VARCHAR(100) UNIQUE
-   `description` VARCHAR(255) NULL

### 10. `room_type_amenities`

-   `room_type_id` BIGINT PK, FK → room_types.id
-   `amenity_id` BIGINT PK, FK → amenities.id

### 11. `room_images`

-   `id` BIGINT PK
-   `room_type_id` BIGINT FK → room_types.id
-   `image_url` VARCHAR(500)
-   `alt_text` VARCHAR(255) NULL
-   `sort_order` INT

### 12. `rate_plans`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `room_type_id` BIGINT FK → room_types.id
-   `name` VARCHAR(100)
-   `nightly_price` DECIMAL(12,2)
-   `valid_from` DATE NULL
-   `valid_to` DATE NULL
-   `conditions` JSON NULL
-   `is_active` BOOLEAN

## 7.3 Guests and reservations

### 13. `guests`

-   `id` BIGINT PK
-   `user_id` BIGINT NULL FK → users.id
-   `first_name` VARCHAR(100)
-   `last_name` VARCHAR(100)
-   `email` VARCHAR(255) NULL
-   `phone` VARCHAR(30)
-   `address` TEXT NULL
-   `preferences` JSON NULL

### 14. `guest_documents`

-   `id` BIGINT PK
-   `guest_id` BIGINT FK → guests.id
-   `document_type` VARCHAR(50)
-   `document_reference_encrypted` VARCHAR(500)
-   `storage_key` VARCHAR(500) NULL
-   `verified_by` BIGINT NULL FK → users.id
-   `verified_at` DATETIME NULL

### 15. `bookings`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `booking_reference` VARCHAR(30) UNIQUE
-   `guest_id` BIGINT FK → guests.id
-   `created_by` BIGINT NULL FK → users.id
-   `check_in_date` DATE
-   `check_out_date` DATE
-   `adults` INT
-   `children` INT
-   `booking_status` VARCHAR(30)
-   `source` VARCHAR(30)
-   `special_requests` TEXT NULL
-   `subtotal` DECIMAL(12,2)
-   `tax_total` DECIMAL(12,2)
-   `discount_total` DECIMAL(12,2)
-   `grand_total` DECIMAL(12,2)

### 16. `booking_rooms`

-   `id` BIGINT PK
-   `booking_id` BIGINT FK → bookings.id
-   `room_id` BIGINT FK → rooms.id
-   `rate_plan_id` BIGINT NULL FK → rate_plans.id
-   `adults` INT
-   `children` INT
-   `nightly_rate` DECIMAL(12,2)
-   `line_total` DECIMAL(12,2)

### 17. `booking_guests`

-   `id` BIGINT PK
-   `booking_id` BIGINT FK → bookings.id
-   `guest_id` BIGINT FK → guests.id
-   `is_primary` BOOLEAN

### 18. `booking_status_history`

-   `id` BIGINT PK
-   `booking_id` BIGINT FK → bookings.id
-   `old_status` VARCHAR(30) NULL
-   `new_status` VARCHAR(30)
-   `changed_by` BIGINT NULL FK → users.id
-   `reason` TEXT NULL
-   `created_at` DATETIME

### 19. `cancellation_policies`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `name` VARCHAR(100)
-   `policy_rules` JSON
-   `is_active` BOOLEAN

### 20. `booking_cancellations`

-   `id` BIGINT PK
-   `booking_id` BIGINT UNIQUE FK → bookings.id
-   `cancelled_by` BIGINT NULL FK → users.id
-   `reason` TEXT NULL
-   `cancellation_fee` DECIMAL(12,2)
-   `refund_due` DECIMAL(12,2)
-   `cancelled_at` DATETIME

## 7.4 Stay, folio, invoice and payment

### 21. `guest_folios`

-   `id` BIGINT PK
-   `booking_id` BIGINT FK → bookings.id
-   `guest_id` BIGINT FK → guests.id
-   `folio_status` VARCHAR(30)
-   `opened_at` DATETIME
-   `closed_at` DATETIME NULL
-   `balance` DECIMAL(12,2)

### 22. `folio_items`

-   `id` BIGINT PK
-   `folio_id` BIGINT FK → guest_folios.id
-   `item_type` VARCHAR(40)
-   `description` VARCHAR(255)
-   `quantity` DECIMAL(10,2)
-   `unit_price` DECIMAL(12,2)
-   `tax_amount` DECIMAL(12,2)
-   `line_total` DECIMAL(12,2)
-   `source_reference` VARCHAR(100) NULL

### 23. `invoices`

-   `id` BIGINT PK
-   `invoice_number` VARCHAR(40) UNIQUE
-   `folio_id` BIGINT FK → guest_folios.id
-   `issued_at` DATETIME
-   `due_at` DATETIME NULL
-   `subtotal` DECIMAL(12,2)
-   `tax_total` DECIMAL(12,2)
-   `discount_total` DECIMAL(12,2)
-   `total_amount` DECIMAL(12,2)
-   `invoice_status` VARCHAR(30)
-   `snapshot` JSON NULL

### 24. `payments`

-   `id` BIGINT PK
-   `folio_id` BIGINT FK → guest_folios.id
-   `invoice_id` BIGINT NULL FK → invoices.id
-   `payment_reference` VARCHAR(80) UNIQUE
-   `amount` DECIMAL(12,2)
-   `currency_code` CHAR(3)
-   `method` VARCHAR(30)
-   `payment_status` VARCHAR(30)
-   `provider_reference` VARCHAR(150) NULL
-   `received_by` BIGINT NULL FK → users.id
-   `paid_at` DATETIME NULL

### 25. `refunds`

-   `id` BIGINT PK
-   `payment_id` BIGINT FK → payments.id
-   `amount` DECIMAL(12,2)
-   `reason` TEXT
-   `refund_status` VARCHAR(30)
-   `approved_by` BIGINT NULL FK → users.id
-   `provider_reference` VARCHAR(150) NULL
-   `created_at` DATETIME

## 7.5 Housekeeping and maintenance

### 26. `housekeeping_tasks`

-   `id` BIGINT PK
-   `room_id` BIGINT FK → rooms.id
-   `booking_id` BIGINT NULL FK → bookings.id
-   `assigned_to` BIGINT NULL FK → users.id
-   `task_type` VARCHAR(50)
-   `priority` VARCHAR(20)
-   `task_status` VARCHAR(30)
-   `due_at` DATETIME NULL
-   `started_at` DATETIME NULL
-   `completed_at` DATETIME NULL
-   `notes` TEXT NULL

### 27. `room_inspections`

-   `id` BIGINT PK
-   `room_id` BIGINT FK → rooms.id
-   `inspected_by` BIGINT FK → users.id
-   `inspection_status` VARCHAR(30)
-   `checklist` JSON
-   `notes` TEXT NULL
-   `inspected_at` DATETIME

### 28. `maintenance_requests`

-   `id` BIGINT PK
-   `room_id` BIGINT NULL FK → rooms.id
-   `reported_by` BIGINT FK → users.id
-   `assigned_to` BIGINT NULL FK → users.id
-   `title` VARCHAR(180)
-   `description` TEXT
-   `priority` VARCHAR(20)
-   `request_status` VARCHAR(30)
-   `estimated_cost` DECIMAL(12,2) NULL
-   `actual_cost` DECIMAL(12,2) NULL
-   `completed_at` DATETIME NULL

### 29. `maintenance_logs`

-   `id` BIGINT PK
-   `request_id` BIGINT FK → maintenance_requests.id
-   `user_id` BIGINT FK → users.id
-   `work_note` TEXT
-   `parts_used` JSON NULL
-   `logged_at` DATETIME

## 7.6 Restaurant and inventory

### 30. `menu_categories`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `name` VARCHAR(100)
-   `sort_order` INT
-   `is_active` BOOLEAN

### 31. `menu_items`

-   `id` BIGINT PK
-   `category_id` BIGINT FK → menu_categories.id
-   `name` VARCHAR(150)
-   `description` TEXT NULL
-   `price` DECIMAL(12,2)
-   `is_available` BOOLEAN
-   `dietary_tags` JSON NULL

### 32. `food_orders`

-   `id` BIGINT PK
-   `order_number` VARCHAR(40) UNIQUE
-   `guest_id` BIGINT NULL FK → guests.id
-   `room_id` BIGINT NULL FK → rooms.id
-   `booking_id` BIGINT NULL FK → bookings.id
-   `order_type` VARCHAR(30)
-   `order_status` VARCHAR(30)
-   `subtotal` DECIMAL(12,2)
-   `tax_total` DECIMAL(12,2)
-   `created_by` BIGINT FK → users.id
-   `created_at` DATETIME

### 33. `food_order_items`

-   `id` BIGINT PK
-   `order_id` BIGINT FK → food_orders.id
-   `menu_item_id` BIGINT FK → menu_items.id
-   `item_name_snapshot` VARCHAR(150)
-   `quantity` INT
-   `unit_price` DECIMAL(12,2)
-   `line_total` DECIMAL(12,2)
-   `special_instructions` TEXT NULL

### 34. `suppliers`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `name` VARCHAR(180)
-   `contact_person` VARCHAR(120) NULL
-   `email` VARCHAR(255) NULL
-   `phone` VARCHAR(30) NULL
-   `address` TEXT NULL

### 35. `inventory_items`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `supplier_id` BIGINT NULL FK → suppliers.id
-   `name` VARCHAR(150)
-   `sku` VARCHAR(80) UNIQUE
-   `unit` VARCHAR(30)
-   `quantity_on_hand` DECIMAL(12,3)
-   `reorder_level` DECIMAL(12,3)
-   `unit_cost` DECIMAL(12,2)

### 36. `stock_movements`

-   `id` BIGINT PK
-   `inventory_item_id` BIGINT FK → inventory_items.id
-   `movement_type` VARCHAR(30)
-   `quantity` DECIMAL(12,3)
-   `reference_type` VARCHAR(50) NULL
-   `reference_id` BIGINT NULL
-   `recorded_by` BIGINT FK → users.id
-   `reason` TEXT NULL
-   `created_at` DATETIME

### 37. `purchase_orders`

-   `id` BIGINT PK
-   `supplier_id` BIGINT FK → suppliers.id
-   `order_number` VARCHAR(40) UNIQUE
-   `order_status` VARCHAR(30)
-   `total_amount` DECIMAL(12,2)
-   `ordered_by` BIGINT FK → users.id
-   `ordered_at` DATETIME
-   `received_at` DATETIME NULL

## 7.7 Staff, communications and governance

### 38. `departments`

-   `id` BIGINT PK
-   `hotel_id` BIGINT FK → hotels.id
-   `name` VARCHAR(100)
-   `description` TEXT NULL

### 39. `employees`

-   `id` BIGINT PK
-   `user_id` BIGINT UNIQUE FK → users.id
-   `department_id` BIGINT NULL FK → departments.id
-   `job_title` VARCHAR(100)
-   `employment_status` VARCHAR(30)
-   `hire_date` DATE
-   `emergency_contact` JSON NULL

### 40. `shifts`

-   `id` BIGINT PK
-   `employee_id` BIGINT FK → employees.id
-   `shift_date` DATE
-   `start_time` DATETIME
-   `end_time` DATETIME
-   `shift_status` VARCHAR(30)

### 41. `attendance`

-   `id` BIGINT PK
-   `employee_id` BIGINT FK → employees.id
-   `check_in_at` DATETIME NULL
-   `check_out_at` DATETIME NULL
-   `attendance_status` VARCHAR(30)
-   `notes` TEXT NULL

### 42. `notifications`

-   `id` BIGINT PK
-   `user_id` BIGINT FK → users.id
-   `title` VARCHAR(180)
-   `message` TEXT
-   `channel` VARCHAR(30)
-   `notification_status` VARCHAR(30)
-   `metadata` JSON NULL
-   `read_at` DATETIME NULL
-   `created_at` DATETIME

### 43. `reviews`

-   `id` BIGINT PK
-   `booking_id` BIGINT FK → bookings.id
-   `guest_id` BIGINT FK → guests.id
-   `rating` INT
-   `comment` TEXT NULL
-   `moderation_status` VARCHAR(30)
-   `created_at` DATETIME

### 44. `complaints`

-   `id` BIGINT PK
-   `guest_id` BIGINT NULL FK → guests.id
-   `booking_id` BIGINT NULL FK → bookings.id
-   `category` VARCHAR(80)
-   `description` TEXT
-   `complaint_status` VARCHAR(30)
-   `assigned_to` BIGINT NULL FK → users.id
-   `resolution_note` TEXT NULL
-   `created_at` DATETIME

### 45. `audit_logs`

-   `id` BIGINT PK
-   `user_id` BIGINT NULL FK → users.id
-   `action` VARCHAR(120)
-   `entity_type` VARCHAR(100)
-   `entity_id` VARCHAR(80)
-   `before_data` JSON NULL
-   `after_data` JSON NULL
-   `ip_address` VARCHAR(45) NULL
-   `created_at` DATETIME

## 7.8 Relationship summary

-   One hotel has many room types, rooms, rate plans, bookings,
    departments and menu categories.
-   One room type has many rooms and can have many amenities through
    `room_type_amenities`.
-   One guest can have many bookings and guest documents.
-   One booking belongs to one primary guest and can contain multiple
    rooms through `booking_rooms`.
-   One booking can have multiple additional guests through
    `booking_guests`.
-   One booking has status history and may have one cancellation record.
-   One booking can have a guest folio; a folio has many folio items,
    invoices and payments.
-   One payment can have multiple refund records.
-   One room can have many housekeeping tasks, inspections and
    maintenance requests.
-   One food order has many food order items.
-   One supplier can be linked to many inventory items and purchase
    orders.
-   One employee belongs to a user account and may have many shifts and
    attendance records.
-   One user can receive many notifications and create many audit log
    entries.

Use explicit SQLAlchemy relationships and foreign keys. Add indexes on
foreign-key columns and frequently searched fields such as booking
reference, room number, dates, status and invoice number.

## 7.9 JSON column examples

Use JSON only for flexible or variable-shaped data. Keep frequently
filtered business facts in normal relational columns.

Example `hotels.settings`:

``` json
{
  "allow_online_booking": true,
  "default_check_in_time": "14:00",
  "default_check_out_time": "12:00",
  "enable_room_service": true
}
```

Example `room_inspections.checklist`:

``` json
{
  "bed_clean": true,
  "bathroom_clean": true,
  "towels_available": true,
  "air_conditioning_working": true,
  "remarks": "Replace one light bulb"
}
```

Example `guests.preferences`:

``` json
{
  "smoking_preference": "non_smoking",
  "pillow_preference": "firm",
  "communication_language": "en"
}
```

Example `notifications.metadata`:

``` json
{
  "booking_id": 125,
  "booking_reference": "HX-2026-00125",
  "action_url": "/customer/bookings/125"
}
```

Example `audit_logs.before_data` and `after_data`:

``` json
{
  "before": {"operational_status": "dirty"},
  "after": {"operational_status": "available"}
}
```

Do not store password hashes, payment card data, secrets or unnecessary
identity data in JSON columns.

------------------------------------------------------------------------

# 8. API Endpoint Plan

Prefix all endpoints with `/api/v1`. Use plural resource names and
consistent response/error formats.

## 8.1 Authentication

  Method   Endpoint                  Purpose
  -------- ------------------------- -----------------------
  POST     `/auth/register`          Guest registration
  POST     `/auth/login`             Login and token issue
  POST     `/auth/refresh`           Refresh access token
  POST     `/auth/logout`            Revoke refresh token
  POST     `/auth/forgot-password`   Request reset
  POST     `/auth/reset-password`    Reset password
  GET      `/auth/me`                Current user

## 8.2 Admin

  Method      Endpoint                    Purpose
  ----------- --------------------------- -----------------------
  GET         `/admin/dashboard`          Full overview
  GET/POST    `/admin/users`              List/create users
  GET/PATCH   `/admin/users/{id}`         User details/update
  POST        `/admin/users/{id}/roles`   Assign roles
  GET/POST    `/admin/roles`              Role management
  GET/POST    `/admin/permissions`        Permission management
  GET/PATCH   `/admin/settings`           Hotel settings
  GET         `/admin/audit-logs`         Audit history

## 8.3 Manager

  Method   Endpoint                          Purpose
  -------- --------------------------------- ----------------------
  GET      `/manager/dashboard`              Operational overview
  GET      `/manager/arrivals`               Expected arrivals
  GET      `/manager/departures`             Expected departures
  GET      `/manager/approvals`              Pending approvals
  POST     `/manager/refunds/{id}/approve`   Approve refund
  GET      `/manager/performance`            Hotel KPIs

## 8.4 Receptionist

  Method   Endpoint                                    Purpose
  -------- ------------------------------------------- ------------------------
  GET      `/receptionist/dashboard`                   Front-desk overview
  POST     `/receptionist/walk-in-bookings`            Create walk-in booking
  GET      `/receptionist/guests/search`               Search guest
  POST     `/receptionist/check-in/{booking_id}`       Check-in
  POST     `/receptionist/check-out/{booking_id}`      Check-out
  POST     `/receptionist/bookings/{id}/assign-room`   Assign room
  POST     `/receptionist/bookings/{id}/charges`       Add permitted charge

## 8.5 Customer

  Method   Endpoint                           Purpose
  -------- ---------------------------------- ------------------------
  GET      `/customer/dashboard`              Guest dashboard
  GET      `/customer/profile`                Own profile
  PATCH    `/customer/profile`                Update own profile
  GET      `/customer/bookings`               Own bookings
  GET      `/customer/bookings/{id}`          Own booking details
  POST     `/customer/bookings`               Create reservation
  POST     `/customer/bookings/{id}/cancel`   Request cancellation
  GET      `/customer/invoices`               Own invoices
  GET      `/customer/payments`               Own payments
  POST     `/customer/reviews`                Submit eligible review
  POST     `/customer/complaints`             Submit complaint

## 8.6 Housekeeping

  Method   Endpoint                                Purpose
  -------- --------------------------------------- -------------------
  GET      `/housekeeping/dashboard`               Task overview
  GET      `/housekeeping/tasks`                   Assigned tasks
  PATCH    `/housekeeping/tasks/{id}/status`       Update task
  POST     `/housekeeping/tasks/{id}/complete`     Complete task
  POST     `/housekeeping/rooms/{id}/inspection`   Submit inspection
  POST     `/housekeeping/rooms/{id}/issue`        Report issue

## 8.7 Restaurant

  Method     Endpoint                                  Purpose
  ---------- ----------------------------------------- ---------------------
  GET        `/restaurant/dashboard`                   Order overview
  GET/POST   `/restaurant/menu`                        Menu list/create
  PATCH      `/restaurant/menu/{id}`                   Update item
  GET        `/restaurant/orders`                      Order queue
  POST       `/restaurant/orders`                      Create order
  PATCH      `/restaurant/orders/{id}/status`          Update order
  POST       `/restaurant/orders/{id}/post-to-folio`   Add approved charge

## 8.8 Accountant

  Method     Endpoint                                Purpose
  ---------- --------------------------------------- ----------------------
  GET        `/accountant/dashboard`                 Financial overview
  GET        `/accountant/payments`                  Payment records
  POST       `/accountant/payments/{id}/reconcile`   Reconcile payment
  GET/POST   `/accountant/expenses`                  Expense records
  GET        `/accountant/reports/revenue`           Revenue report
  GET        `/accountant/reports/outstanding`       Outstanding balances
  GET        `/accountant/reports/refunds`           Refund report

## 8.9 Maintenance

  Method   Endpoint                                Purpose
  -------- --------------------------------------- ------------------------
  GET      `/maintenance/dashboard`                Assigned work overview
  GET      `/maintenance/requests`                 Request list
  POST     `/maintenance/requests`                 Create request
  PATCH    `/maintenance/requests/{id}`            Update request
  POST     `/maintenance/requests/{id}/logs`       Add work log
  POST     `/maintenance/requests/{id}/complete`   Mark work complete

## 8.10 Shared domain endpoints

  ----------------------------------------------------------------------------
  Method                  Endpoint                     Purpose
  ----------------------- ---------------------------- -----------------------
  GET                     `/rooms`                     Room catalogue

  GET                     `/rooms/{id}`                Room details

  GET                     `/rooms/availability`        Search availability

  POST                    `/rooms`                     Create room (permission
                                                       protected)

  PATCH                   `/rooms/{id}`                Update room

  GET                     `/bookings/{id}`             Booking details
                                                       (ownership/permission
                                                       protected)

  PATCH                   `/bookings/{id}`             Modify booking (policy
                                                       protected)

  GET                     `/invoices/{id}`             Invoice details

  GET                     `/notifications`             Current user's
                                                       notifications

  PATCH                   `/notifications/{id}/read`   Mark notification read
  ----------------------------------------------------------------------------

------------------------------------------------------------------------

# 9. Critical Business Workflows

## 9.1 Online booking workflow

1.  Guest selects check-in and check-out dates.
2.  API validates dates and guest count.
3.  Availability service finds rooms that can accommodate the guest.
4.  Guest selects a room and rate plan.
5.  Backend calculates price from trusted database values; never trust a
    browser-supplied total.
6.  Backend starts a transaction.
7.  Backend rechecks availability under concurrency-safe locking.
8.  Booking and booking-room records are inserted.
9.  Booking status is set according to the payment/confirmation policy.
10. Transaction commits.
11. Confirmation notification is queued.

## 9.2 Payment workflow

1.  Create a payment attempt for an invoice or folio.
2.  Validate amount and currency against server-side outstanding
    balance.
3.  Record payment result.
4.  Update invoice/folio balance in a transaction.
5.  Record provider reference, if applicable.
6.  Queue receipt notification.
7.  Handle duplicate provider callbacks idempotently.

## 9.3 Room checkout workflow

1.  Verify booking is checked in.
2.  Calculate room charges for occupied nights.
3.  Retrieve restaurant and extra-service folio items.
4.  Apply taxes and approved discounts.
5.  Calculate outstanding amount.
6.  Record payment or approved settlement.
7.  Issue final invoice.
8.  Mark booking checked out.
9.  Mark room dirty.
10. Create housekeeping task.

## 9.4 Housekeeping workflow

`Checkout → Dirty room → Task created → Staff assigned → In progress → Cleaned → Inspection → Available`

If inspection fails, return the task to the appropriate status. A room
must not become available merely because a cleaning task was marked
complete if inspection is required by hotel policy.

## 9.5 Maintenance workflow

`Issue reported → Request created → Assigned → In progress → Work completed → Inspection → Closed`

If a room is unsafe or unavailable, mark it out of service and exclude
it from room availability until authorized staff release it.

------------------------------------------------------------------------

# 10. Frontend Pages and UI Plan

Build a responsive professional interface with a shared design system.

## 10.1 Public pages

-   Landing page.
-   Hotel overview/about.
-   Room listing.
-   Room detail.
-   Availability search.
-   Booking checkout.
-   Contact page.
-   Login and registration.

## 10.2 Admin pages

-   Admin dashboard.
-   Users and staff.
-   Roles and permissions.
-   Room types and rooms.
-   Hotel settings.
-   Audit logs.
-   Reports.

## 10.3 Manager pages

-   Manager dashboard.
-   Arrivals/departures.
-   Occupancy calendar.
-   Approvals.
-   Staff operations.
-   Performance reports.

## 10.4 Receptionist pages

-   Front-desk dashboard.
-   New reservation.
-   Walk-in registration.
-   Guest search/profile.
-   Room assignment.
-   Check-in.
-   Checkout and folio.
-   Invoice print view.

## 10.5 Customer pages

-   Guest dashboard.
-   Search rooms.
-   Room details.
-   Booking checkout.
-   My reservations.
-   Payment history.
-   Invoices.
-   Reviews and complaints.
-   Profile and preferences.

## 10.6 Housekeeping pages

-   Task dashboard.
-   My assigned rooms.
-   Task detail.
-   Cleaning checklist.
-   Inspection submission.
-   Issue reporting.

## 10.7 Restaurant pages

-   Order queue.
-   Menu management.
-   New order.
-   Room-service orders.
-   Order detail.
-   Sales summary.

## 10.8 Accountant pages

-   Finance dashboard.
-   Payments.
-   Refunds.
-   Expenses.
-   Reconciliation.
-   Financial reports.

## 10.9 Maintenance pages

-   Maintenance dashboard.
-   Assigned requests.
-   Request detail.
-   Work log.
-   Completion/inspection.

UI requirements: - Responsive sidebar and top navigation. - Clear status
badges. - Search, filters, pagination and sorting. - Form validation
with useful error messages. - Confirmation dialog for destructive
actions. - Loading, empty and error states. - Accessible labels and
keyboard navigation. - Consistent date, currency and number formatting.

------------------------------------------------------------------------

# 11. Security Requirements

-   Hash passwords with Argon2 or bcrypt.
-   Use HTTPS in production.
-   Keep `SECRET_KEY`, database credentials and provider keys in `.env`.
-   Commit `.env.example`, never the real `.env`.
-   Use short-lived access tokens and refresh-token rotation.
-   Revoke refresh tokens on logout and password reset.
-   Enforce role and permission checks on every protected endpoint.
-   Enforce guest ownership checks for bookings, invoices and payments.
-   Validate all request bodies with Pydantic.
-   Use SQLAlchemy parameterized queries; never concatenate user input
    into SQL.
-   Apply rate limiting to login, password reset and public booking
    endpoints.
-   Validate uploaded file type and size; store uploads outside
    executable paths.
-   Restrict identity-document access and encrypt sensitive references.
-   Do not store card numbers or CVV.
-   Add audit logs for financial adjustments, role changes, refunds and
    booking status changes.
-   Use secure CORS allowlists.
-   Return safe error messages; do not expose stack traces in
    production.
-   Back up the database and test restoration.

------------------------------------------------------------------------

# 12. Validation and Business Rules

-   Check-out date must be later than check-in date.
-   Guest count must not exceed room capacity.
-   Room must belong to the correct hotel.
-   Inactive room types cannot be booked.
-   Booking totals must be calculated by the backend.
-   Reservation dates cannot overlap for the same room when statuses
    block inventory.
-   Cancelled and rejected bookings do not block inventory.
-   Check-in requires a confirmed booking and ready room.
-   Checkout requires a checked-in booking.
-   Payment amount must be positive and cannot exceed allowed
    outstanding amount unless overpayment policy explicitly supports it.
-   Refund total cannot exceed captured/settled payment amount.
-   Only eligible completed stays can be reviewed.
-   Staff can update only tasks assigned to them unless elevated
    permission exists.
-   A maintenance-blocked room cannot be assigned to a new booking.
-   All financial amounts use decimal arithmetic and a defined currency.

------------------------------------------------------------------------

# 13. Configuration and Environment Variables

Example `.env.example`:

``` env
APP_NAME=HotelX Pro
APP_ENV=development
DEBUG=true
API_V1_PREFIX=/api/v1

DATABASE_URL=mysql+pymysql://hotel_user:password@localhost:3306/hotelx_db

SECRET_KEY=replace-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=20
REFRESH_TOKEN_EXPIRE_DAYS=7
ALGORITHM=HS256

FRONTEND_ORIGIN=http://127.0.0.1:5500

SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
EMAIL_FROM=

REDIS_URL=redis://localhost:6379/0
```

Use a separate database account with limited permissions. Use a strong
random secret in real environments.

------------------------------------------------------------------------

# 14. Requirements and Installation Plan

Suggested `requirements.txt`:

``` text
fastapi
uvicorn[standard]
sqlalchemy
pymysql
alembic
pydantic
pydantic-settings
python-multipart
python-jose[cryptography]
passlib[argon2]
email-validator
jinja2
pytest
httpx
```

Optional additions when needed:

``` text
redis
celery
```

Install and run (Windows PowerShell):

``` powershell
python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

# Create the MySQL database first, then configure .env.

alembic upgrade head

uvicorn app.main:app --reload
```

Open: - Application API: `http://127.0.0.1:8000` - Swagger UI:
`http://127.0.0.1:8000/docs` - ReDoc: `http://127.0.0.1:8000/redoc`

Use Alembic migrations for schema changes. Do not rely on
`Base.metadata.create_all()` as the production migration strategy.

------------------------------------------------------------------------

# 15. Testing Strategy

## 15.1 Unit tests

Test: - Price calculation. - Tax and discount calculation. - Booking
date validation. - Date overlap logic. - Room capacity. - Cancellation
fee calculation. - Refund limits. - Permission checks.

## 15.2 API integration tests

Test: - Guest registration and login. - Staff login and role access. -
Guest cannot view another guest's booking. - Receptionist can create a
walk-in reservation. - Housekeeping cannot access accountant
endpoints. - Accountant cannot modify room status without permission. -
Booking creation and cancellation. - Check-in and checkout. - Payment
and refund. - Restaurant order posting to folio.

## 15.3 Concurrency tests

Simulate two requests attempting to reserve the same room for
overlapping dates. Exactly one should succeed if only one room is
available.

## 15.4 Acceptance criteria

The MVP is not complete until: - Each role has its own working dashboard
and protected router. - A guest can search and request a reservation. -
The system prevents overlapping room reservations. - Receptionist can
check in and check out a guest. - Checkout creates a housekeeping
task. - Invoice and payment totals are correct. - Guests can access only
their own records. - API tests cover the critical workflows. - Database
migrations can build the schema from an empty database.

------------------------------------------------------------------------

# 16. Development Roadmap

Build in phases. Do not start all modules at once.

## Phase 1 --- Foundation

-   Create project structure.
-   Configure FastAPI and MySQL.
-   Configure SQLAlchemy and Alembic.
-   Create base models and common schemas.
-   Implement logging and error handling.

**Deliverable:** API starts and connects to MySQL; first migration
works.

## Phase 2 --- Authentication and RBAC

-   User, role and permission tables.
-   Registration and login.
-   JWT access/refresh flow.
-   Role-specific dependencies.
-   Seed roles and permissions.
-   Separate role routers.

**Deliverable:** Every role can log in and access only authorized
endpoints.

## Phase 3 --- Hotel, Rooms and Availability

-   Hotel settings.
-   Room types and amenities.
-   Rooms and rate plans.
-   Room catalogue APIs.
-   Availability service.
-   Room management frontend.

**Deliverable:** Admin can manage rooms and guests can search
availability.

## Phase 4 --- Reservations and Guests

-   Guest profiles.
-   Booking tables and relationships.
-   Booking reference generator.
-   Online and walk-in reservation.
-   Cancellation workflow.
-   Booking status history.

**Deliverable:** Complete reservation lifecycle with double-booking
protection.

## Phase 5 --- Check-in, Checkout and Billing

-   Guest folio.
-   Folio items.
-   Invoices.
-   Payments and refunds.
-   Check-in/check-out.
-   Printable invoice.

**Deliverable:** A guest can complete a stay and receive a final bill.

## Phase 6 --- Housekeeping and Maintenance

-   Housekeeping tasks.
-   Staff assignment.
-   Cleaning checklist and inspection.
-   Maintenance requests and logs.
-   Room readiness rules.

**Deliverable:** Checkout automatically triggers room-cleaning
operations.

## Phase 7 --- Restaurant and Inventory

-   Menu and categories.
-   Food orders and order items.
-   Room-service workflow.
-   Folio charge integration.
-   Suppliers, inventory and stock movements.

**Deliverable:** Restaurant orders can be tracked and authorized room
charges appear on guest folios.

## Phase 8 --- Staff, Notifications and Reports

-   Employee, department and shift records.
-   Attendance.
-   In-app notifications and email tasks.
-   Dashboard KPIs.
-   Revenue and occupancy reports.

**Deliverable:** Management and accounting dashboards work with real
database data.

## Phase 9 --- Frontend Completion and QA

-   Responsive dashboards for every role.
-   Form validation and error states.
-   End-to-end workflows.
-   Security checks.
-   Automated tests.
-   Demo data and documentation.

**Deliverable:** Demonstrable, tested university project.

## Phase 10 --- Optional Advanced Extensions

-   QR room service.
-   AI hotel FAQ assistant.
-   Occupancy forecasting.
-   Dynamic pricing suggestions.
-   Multi-branch support.
-   WebSocket live updates.

------------------------------------------------------------------------

# 17. Recommended Implementation Order

For a reliable build, follow this order:

1.  `core/config.py` and `core/database.py`
2.  SQLAlchemy base and model registration
3.  Alembic setup and first migration
4.  Users, roles and permissions
5.  Authentication and authorization dependencies
6.  Separate role routers and dashboard endpoints
7.  Hotels, room types, amenities and rooms
8.  Availability and booking service
9.  Guest profiles and reservation APIs
10. Folio, invoice, payment and refund services
11. Check-in/check-out
12. Housekeeping and maintenance
13. Restaurant and inventory
14. Staff, notifications and reports
15. Frontend dashboards and integration
16. Tests, documentation and deployment

------------------------------------------------------------------------

# 18. Important Design Decisions

1.  **Separate role routers:** Required. Each role has its own router
    file and URL namespace.
2.  **Shared business services:** Role routers call shared service
    functions to avoid duplicate logic.
3.  **Shared domain endpoints:** Resources such as rooms and bookings
    can have module routers, but every endpoint must apply permission
    and ownership checks.
4.  **One source of truth:** Booking, payment, room status and invoice
    data must be stored in the database, not only in frontend state.
5.  **Transactional workflows:** Booking, payment allocation, refund and
    checkout must use database transactions.
6.  **Money safety:** Use `DECIMAL`, not Python/SQL floating-point
    arithmetic for currency.
7.  **Room status separation:** Physical room condition is separate from
    booking status and date availability.
8.  **JSON with purpose:** Use JSON for flexible metadata and
    checklists, not as a replacement for relational tables.
9.  **Migrations:** Use Alembic to evolve the database safely.
10. **MVP first:** Complete booking → check-in → folio/payment →
    checkout → housekeeping before optional AI or automation features.

------------------------------------------------------------------------

# 19. Final Project Deliverables

At project submission, include: - Complete source code. - SQLAlchemy
models and Alembic migrations. - MySQL schema and seed data. - Separate
role-based routers. - Pydantic request/response schemas. - Service layer
and authorization dependencies. - Responsive frontend. - Swagger API
documentation. - Postman collection. - ER diagram. - Test cases and test
results. - README with setup instructions. - Screenshots of each role
dashboard. - Demo accounts for each role (development only; force
password changes and never publish real credentials).

**Final goal:** A modular, secure and demonstrable Smart Hotel
Management System built with FastAPI, SQLAlchemy and MySQL, with
independent routers for every role and a complete end-to-end hotel
workflow.
