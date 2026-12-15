# HotelX Pro — Core Operational Workflows

## 1. Concurrency-Safe Online & Walk-In Booking
1. Validate `[check_in_date, check_out_date)` (`check_out > check_in`).
2. Lock requested `rooms` rows (`SELECT ... FOR UPDATE`) in sorted room ID order.
3. Verify hotel ownership, active `room_type`, sellable `operational_status`, capacity, and zero overlapping active bookings (`existing.check_in < req.check_out AND existing.check_out > req.check_in`).
4. Calculate subtotal, discount, tax, and grand total strictly on backend using `Decimal`.
5. Commit booking + `booking_rooms` + `booking_status_history` + `audit_logs`, then dispatch confirmation notification best-effort.

## 2. Check-In & Check-Out Lifecycle
- **Check-In:** Confirmed booking + every assigned room `operational_status == available` -> verify optional identity doc (Fernet encrypted) -> rooms `occupied`, booking `checked_in`, open `GuestFolio` seeded with room & tax lines.
- **Check-Out:** Checked-in booking -> apply approved checkout discount/payment -> settle/verify policy -> issue final `Invoice` with immutable JSON snapshot -> booking `checked_out` -> rooms marked `dirty` -> automatic `CHECKOUT_CLEANING` `HousekeepingTask` created.

## 3. Housekeeping & Maintenance Gating
- Completing a cleaning task leaves room in `cleaning` when `require_cleaning_inspection` policy is active; only a `passed` `RoomInspection` releases the room to `available`.
- Maintenance requests flagged `marks_room_out_of_service` immediately move the room to `out_of_service` (excluded from availability search and sellable KPI denominators); completion moves it to `dirty` for housekeeping inspection.
