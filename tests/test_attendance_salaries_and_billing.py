from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.constants import RoleName
from app.models.room import Room
from app.models.room_type import RoomType
from app.services.hotel_service import get_or_create_default_hotel
from tests.conftest import create_user_with_role, login_headers


def test_staff_onboarding_salary_and_attendance_flow(client: TestClient, db: Session) -> None:
    get_or_create_default_hotel(db, 1)
    db.commit()

    create_user_with_role(db, email="adm_hr@hotelxpro.local", role_name=RoleName.SUPER_ADMIN.value)
    create_user_with_role(db, email="mgr_hr@hotelxpro.local", role_name=RoleName.HOTEL_MANAGER.value)
    adm_h = login_headers(client, "adm_hr@hotelxpro.local")
    mgr_h = login_headers(client, "mgr_hr@hotelxpro.local")

    dept = client.post("/api/v1/employees/departments", json={"name": "Kitchen"}, headers=adm_h)
    assert dept.status_code == 201

    staff = client.post(
        "/api/v1/employees/staff",
        json={
            "full_name": "Chef Bilal",
            "email": "bilal_chef@hotelxpro.local",
            "password": "Password@123",
            "role_names": [RoleName.RESTAURANT.value],
            "department_id": dept.json()["id"],
            "job_title": "Head Chef",
            "hire_date": date.today().isoformat(),
            "monthly_salary": "1800.00",
        },
        headers=adm_h,
    )
    assert staff.status_code == 201
    assert float(staff.json()["monthly_salary"]) == 1800.0

    updated = client.put(
        f"/api/v1/employees/by-user/{staff.json()['user_id']}",
        json={"monthly_salary": "2400.00", "job_title": "Executive Chef"},
        headers=adm_h,
    )
    assert updated.status_code == 200
    assert float(updated.json()["monthly_salary"]) == 2400.0

    roster = client.get("/api/v1/employees/roster", headers=adm_h)
    assert roster.status_code == 200
    assert any(r["email"] == "bilal_chef@hotelxpro.local" for r in roster.json())

    # Staff self check-in & check-out
    chef_h = login_headers(client, "bilal_chef@hotelxpro.local", "Password@123")
    ci = client.post("/api/v1/attendance/me/check-in", json={"notes": "Morning shift"}, headers=chef_h)
    assert ci.status_code == 201
    co = client.post("/api/v1/attendance/me/check-out", json={"notes": "Done"}, headers=chef_h)
    assert co.status_code == 200
    assert co.json()["check_out_at"] is not None

    # Manager views staff attendance directory & records
    all_att = client.get("/api/v1/attendance/staff", headers=mgr_h)
    assert all_att.status_code == 200
    assert len(all_att.json()) >= 1

    # Monthly Payroll Ledger: Unpaid -> Partially Paid (with date) -> Fully Paid (with date)
    pay_month = date.today().strftime("%Y-%m")
    advance_date = (date.today() - timedelta(days=5)).isoformat()
    final_date = date.today().isoformat()

    ledger_0 = client.get(f"/api/v1/employees/payroll?pay_month={pay_month}", headers=adm_h).json()
    chef_row0 = next(r for r in ledger_0 if r["user_id"] == staff.json()["user_id"])
    assert chef_row0["payment_status"] == "unpaid"
    assert float(chef_row0["remaining_amount"]) == 2400.0
    assert chef_row0["fully_paid_at"] is None

    p1 = client.post(
        "/api/v1/employees/payroll/pay",
        json={
            "user_id": staff.json()["user_id"],
            "pay_month": pay_month,
            "payment_date": advance_date,
            "amount": "1000.00",
            "payment_method": "cash",
            "reference": "SLIP-01",
        },
        headers=adm_h,
    )
    assert p1.status_code == 201
    ledger_1 = client.get(f"/api/v1/employees/payroll?pay_month={pay_month}", headers=adm_h).json()
    chef_row1 = next(r for r in ledger_1 if r["user_id"] == staff.json()["user_id"])
    assert chef_row1["payment_status"] == "partially_paid"
    assert float(chef_row1["paid_amount"]) == 1000.0
    assert float(chef_row1["remaining_amount"]) == 1400.0
    assert chef_row1["first_paid_at"].startswith(advance_date)
    assert chef_row1["fully_paid_at"] is None

    p2 = client.post(
        "/api/v1/employees/payroll/pay",
        json={
            "user_id": staff.json()["user_id"],
            "pay_month": pay_month,
            "payment_date": final_date,
            "amount": "1400.00",
            "payment_method": "bank_transfer",
            "reference": "SLIP-02",
        },
        headers=adm_h,
    )
    assert p2.status_code == 201
    ledger_2 = client.get(f"/api/v1/employees/payroll?pay_month={pay_month}", headers=adm_h).json()
    chef_row2 = next(r for r in ledger_2 if r["user_id"] == staff.json()["user_id"])
    assert chef_row2["payment_status"] == "paid"
    assert float(chef_row2["paid_amount"]) == 2400.0
    assert float(chef_row2["remaining_amount"]) == 0.0
    assert chef_row2["first_paid_at"].startswith(advance_date)
    assert chef_row2["fully_paid_at"].startswith(final_date)
    assert len(chef_row2["payments"]) == 2

    hist = client.get(f"/api/v1/employees/payroll/history?pay_month={pay_month}", headers=adm_h).json()
    assert len(hist) >= 2


def test_customer_multi_item_auto_bill_and_damage_filtering(client: TestClient, db: Session) -> None:
    get_or_create_default_hotel(db, 1)
    rt = RoomType(hotel_id=1, name="Deluxe", base_price=150, max_adults=2, max_children=1)
    db.add(rt)
    db.flush()
    room = Room(hotel_id=1, room_type_id=rt.id, room_number="301", floor_number=3)
    db.add(room)
    db.commit()

    create_user_with_role(db, email="adm_b@hotelxpro.local", role_name=RoleName.SUPER_ADMIN.value)
    create_user_with_role(db, email="rec_b@hotelxpro.local", role_name=RoleName.RECEPTIONIST.value)
    create_user_with_role(db, email="hk_b@hotelxpro.local", role_name=RoleName.HOUSEKEEPING.value)
    create_user_with_role(db, email="cust_b@example.com", role_name=RoleName.CUSTOMER.value)

    adm_h = login_headers(client, "adm_b@hotelxpro.local")
    rec_h = login_headers(client, "rec_b@hotelxpro.local")
    hk_h = login_headers(client, "hk_b@hotelxpro.local")
    cust_h = login_headers(client, "cust_b@example.com")

    # Menu items
    cat = client.post("/api/v1/dining/menu/categories", json={"name": "Desi"}, headers=adm_h).json()
    d1 = client.post(
        "/api/v1/dining/menu/items",
        json={"category_id": cat["id"], "name": "Chicken Qorma", "price": "15.00"},
        headers=adm_h,
    ).json()
    d2 = client.post(
        "/api/v1/dining/menu/items",
        json={"category_id": cat["id"], "name": "Chicken Karahi", "price": "18.00"},
        headers=adm_h,
    ).json()

    ci = (date.today() + timedelta(days=1)).isoformat()
    co = (date.today() + timedelta(days=2)).isoformat()
    bk = client.post(
        "/api/v1/customer/bookings",
        json={
            "check_in_date": ci,
            "check_out_date": co,
            "adults": 1,
            "rooms": [{"room_id": room.id, "adults": 1, "children": 0}],
        },
        headers=cust_h,
    ).json()

    # Customer places combined multi-item order -> auto-posts to folio + issues live invoice
    ord_r = client.post(
        "/api/v1/dining/orders",
        json={
            "order_type": "room_service",
            "booking_id": bk["id"],
            "items": [
                {"menu_item_id": d1["id"], "quantity": 2},
                {"menu_item_id": d2["id"], "quantity": 1},
            ],
        },
        headers=cust_h,
    )
    assert ord_r.status_code == 201
    assert ord_r.json()["posted_to_folio"] is True

    bills = client.get("/api/v1/customer/bills", headers=cust_h).json()
    assert len(bills) == 1
    assert bills[0]["latest_invoice_id"] is not None
    inv_print = client.get(f"/api/v1/invoices/{bills[0]['latest_invoice_id']}/print", headers=cust_h)
    assert inv_print.status_code == 200
    assert "Chicken Qorma" in inv_print.text and "Chicken Karahi" in inv_print.text

    # Routine maintenance with estimated_cost must NOT appear in damage reports
    client.post(
        "/api/v1/ops/maintenance/requests",
        json={
            "room_id": room.id,
            "category": "electrical",
            "title": "Routine AC Filter",
            "description": "Scheduled filter swap",
            "estimated_cost": "45.00",
        },
        headers=adm_h,
    )
    dmg_req = client.post(
        f"/api/v1/housekeeping/rooms/{room.id}/issue",
        json={
            "room_id": room.id,
            "category": "guest_damage",
            "title": "Broken Lamp",
            "description": "Lamp cracked during stay",
            "estimated_cost": "60.00",
        },
        headers=hk_h,
    )
    assert dmg_req.status_code == 201

    dmg_list = client.get("/api/v1/receptionist/damage-reports", headers=rec_h).json()
    titles = [d["title"] for d in dmg_list]
    assert "Broken Lamp" in titles
    assert "Routine AC Filter" not in titles

    bill_dmg = client.post(
        f"/api/v1/receptionist/damage-reports/{dmg_req.json()['id']}/bill-guest",
        json={"booking_id": bk["id"], "amount": "60.00"},
        headers=rec_h,
    )
    assert bill_dmg.status_code == 200 and bill_dmg.json()["already_billed"] is True
    # Duplicate damage billing rejected
    dup_dmg = client.post(
        f"/api/v1/receptionist/damage-reports/{dmg_req.json()['id']}/bill-guest",
        json={"booking_id": bk["id"], "amount": "60.00"},
        headers=rec_h,
    )
    assert dup_dmg.status_code == 409
