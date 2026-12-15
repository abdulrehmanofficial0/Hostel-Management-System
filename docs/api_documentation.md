# HotelX Pro — API Documentation Summary

Base URL prefix: `/api/v1`

## Authentication (`/auth`)
- `POST /auth/register` — Guest self-registration (returns access + refresh tokens)
- `POST /auth/login` — Supports JSON (`{email, password}`) or OAuth2 form (`username, password`)
- `POST /auth/refresh` — Refresh token rotation with reuse detection
- `POST /auth/logout` — Revoke refresh token(s)
- `POST /auth/forgot-password` / `POST /auth/reset-password` — Reset token flow
- `GET /auth/me` — Current authenticated user profile, roles & permissions

## Role Namespaces
- **Admin (`/admin`)**: `/dashboard`, `/users`, `/users/{id}`, `/users/{id}/roles`, `/roles`, `/permissions`, `/settings`, `/audit-logs`, `/damage-reports`, `/damage-reports/{id}/bill-guest`
- **Manager (`/manager`)**: `/dashboard`, `/arrivals`, `/departures`, `/approvals`, `/refunds/{id}/approve`, `/performance`, `/damage-reports`, `/damage-reports/{id}/bill-guest`
- **Receptionist (`/receptionist`)**: `/dashboard`, `/walk-in-bookings`, `/guests/search`, `/check-in/{booking_id}`, `/check-out/{booking_id}`, `/bookings/{id}/assign-room`, `/bookings/{id}/charges`, `/bills`, `/bookings/{id}/invoice`, `/damage-reports`, `/damage-reports/{id}/bill-guest`
- **Customer (`/customer`)**: `/dashboard`, `/profile`, `/bookings`, `/bookings/{id}`, `/bookings/{id}/cancel`, `/bills`, `/invoices`, `/payments`, `/reviews`, `/complaints`
- **Housekeeping (`/housekeeping`)**: `/dashboard`, `/tasks`, `/tasks/{id}/status`, `/tasks/{id}/complete`, `/rooms/{id}/inspection`, `/rooms/{id}/issue`
- **Restaurant (`/restaurant`)**: `/dashboard`, `/menu`, `/menu/{id}`, `/orders`, `/orders/{id}/status`, `/orders/{id}/post-to-folio`
- **Accountant (`/accountant`)**: `/dashboard`, `/payments`, `/payments/{id}/reconcile`, `/expenses`, `/reports/revenue`, `/reports/outstanding`, `/reports/refunds`
- **Maintenance (`/maintenance`)**: `/dashboard`, `/requests`, `/requests/{id}`, `/requests/{id}/logs`, `/requests/{id}/complete`

## Shared Domain Modules
- `/hotels/current`, `/hotels/current/cancellation-policies`
- `/room-types`, `/room-types/amenities`, `/room-types/rate-plans`
- `/rooms`, `/rooms/availability`, `/rooms/{id}`, `/rooms/{id}/status`
- `/guests`, `/guests/{id}/documents`
- `/bookings`, `/stays/check-in/{id}`, `/stays/check-out/{id}`
- `/invoices/folio/{booking_id}`, `/invoices/{id}`, `/invoices/{id}/print`
- `/payments`, `/refunds`
- `/ops/housekeeping/*`, `/ops/maintenance/*`, `/dining/*`, `/inventory/*`, `/suppliers/*`, `/employees/roster`, `/employees/staff`, `/employees/by-user/{user_id}`, `/attendance/me`, `/attendance/me/check-in`, `/attendance/me/check-out`, `/attendance/staff`, `/attendance/staff/directory`, `/notifications`, `/reviews`, `/complaints`, `/reports/*`
