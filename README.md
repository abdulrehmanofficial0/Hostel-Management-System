# HotelX Pro — Smart Hotel Management System

Full-stack, role-based hotel management platform built with **FastAPI**, **SQLAlchemy 2.0**, **MySQL 8**, **Alembic**, **JWT/OAuth2 + Argon2**, and **HTML5 / Tailwind CSS / Modular ES6 JavaScript**.

## Architecture Highlights
- **8 Independent Role Routers** (`/api/v1/admin`, `/manager`, `/receptionist`, `/customer`, `/housekeeping`, `/restaurant`, `/accountant`, `/maintenance`) + **21 Shared Domain Routers** backed by a unified Service Layer (`app/services/`).
- **49 Relational Tables** (`45` specification tables + `refresh_tokens`, `password_reset_tokens`, `expenses`, `purchase_order_items` for full token rotation, expense tracking, and multi-item purchase order receipts).
- **Concurrency-Safe Double-Booking Protection:** Locks target `rooms` rows (`SELECT ... FOR UPDATE`) in deterministic ID order before validating half-open intervals `[check_in_date, check_out_date)`.
- **Decimal Financial Safety:** All room rates, folios, invoices, taxes, payments, refunds, and expenses use `DECIMAL` (`Numeric(12, 2)`).
- **Strict RBAC & Ownership:** Granular permissions enforced server-side (`require_permissions`, `require_roles`), encrypted guest document references (`Fernet`), and audit trail logging (`audit_logs`).

## Quick Setup (Windows PowerShell)

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Edit .env with your MySQL credentials and a strong random SECRET_KEY

# Create MySQL database:
# CREATE DATABASE hotelx_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

alembic upgrade head
python -m scripts.seed_roles_permissions
python -m scripts.seed_demo_data
uvicorn app.main:app --reload
```

## Access URLs
- **Public Hotel Site & Portals (served by FastAPI):** `http://127.0.0.1:8000/`
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **Health Check:** `http://127.0.0.1:8000/health`

## Development Demo Accounts (`scripts/seed_demo_data.py`)
> Change all passwords and disable demo seeding before any production deployment.

| Role | Email | Password | Portal |
| :--- | :--- | :--- | :--- |
| Super Admin | `admin@hotelxpro.local` | `Admin@12345` | `/ui/pages/admin/index.html` |
| Hotel Manager | `manager@hotelxpro.local` | `Manager@12345` | `/ui/pages/manager/index.html` |
| Receptionist | `reception@hotelxpro.local` | `Reception@12345` | `/ui/pages/receptionist/index.html` |
| Customer / Guest | `guest@hotelxpro.local` | `Guest@12345` | `/ui/pages/customer/index.html` |
| Housekeeping | `housekeeping@hotelxpro.local` | `Housekeeping@12345` | `/ui/pages/housekeeping/index.html` |
| Restaurant | `restaurant@hotelxpro.local` | `Restaurant@12345` | `/ui/pages/restaurant/index.html` |
| Accountant | `accountant@hotelxpro.local` | `Accountant@12345` | `/ui/pages/accountant/index.html` |
| Maintenance | `maintenance@hotelxpro.local` | `Maintenance@12345` | `/ui/pages/maintenance/index.html` |

## Automated Tests
```powershell
pytest -v
```
