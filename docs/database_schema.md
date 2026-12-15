# HotelX Pro — Database Schema & ER Overview

Engine: **MySQL 8 (InnoDB, utf8mb4)** managed via **Alembic** (`migrations/versions/0001_initial_schema.py`).

## Table Groups (49 Tables)
1. **Auth & RBAC (7):** `users`, `roles`, `permissions`, `user_roles`, `role_permissions`, `refresh_tokens`, `password_reset_tokens`
2. **Hotel & Inventory (7):** `hotels`, `room_types`, `rooms`, `amenities`, `room_type_amenities`, `room_images`, `rate_plans`
3. **Guests & Bookings (8):** `guests`, `guest_documents`, `bookings`, `booking_rooms`, `booking_guests`, `booking_status_history`, `cancellation_policies`, `booking_cancellations`
4. **Stay, Billing & Finance (6):** `guest_folios`, `folio_items`, `invoices`, `payments`, `refunds`, `expenses`
5. **Housekeeping & Maintenance (4):** `housekeeping_tasks`, `room_inspections`, `maintenance_requests`, `maintenance_logs`
6. **Restaurant & Stock (9):** `menu_categories`, `menu_items`, `food_orders`, `food_order_items`, `suppliers`, `inventory_items`, `stock_movements`, `purchase_orders`, `purchase_order_items`
7. **Staff, Comms & Audit (8):** `departments`, `employees`, `shifts`, `attendance`, `notifications`, `reviews`, `complaints`, `audit_logs`

## Core Entity Relationship Diagram

```mermaid
erDiagram
    HOTELS ||--o{ ROOM_TYPES : offers
    HOTELS ||--o{ ROOMS : owns
    HOTELS ||--o{ BOOKINGS : hosts
    ROOM_TYPES ||--o{ ROOMS : classifies
    USERS ||--o{ USER_ROLES : assigned
    ROLES ||--o{ USER_ROLES : maps
    ROLES ||--o{ ROLE_PERMISSIONS : grants
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : defines
    USERS ||--o| GUESTS : profile
    GUESTS ||--o{ BOOKINGS : makes
    BOOKINGS ||--o{ BOOKING_ROOMS : reserves
    ROOMS ||--o{ BOOKING_ROOMS : booked_in
    BOOKINGS ||--o| GUEST_FOLIOS : opens
    GUEST_FOLIOS ||--o{ FOLIO_ITEMS : itemizes
    GUEST_FOLIOS ||--o{ INVOICES : bills
    GUEST_FOLIOS ||--o{ PAYMENTS : collects
    PAYMENTS ||--o{ REFUNDS : refunds
    ROOMS ||--o{ HOUSEKEEPING_TASKS : cleaned_via
    ROOMS ||--o{ MAINTENANCE_REQUESTS : repaired_via
    BOOKINGS ||--o{ FOOD_ORDERS : charged_to
```
