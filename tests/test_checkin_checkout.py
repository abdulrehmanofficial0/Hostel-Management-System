from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.constants import RoleName
from tests.conftest import create_user_with_role, login_headers


def test_checkin_checkout_creates_invoice_and_housekeeping_task(
    client: TestClient, db: Session
) -> None:
    create_user_with_role(db, email="adm@stay.local", role_name=RoleName.SUPER_ADMIN.value)
    create_user_with_role(db, email="rec@stay.local", role_name=RoleName.RECEPTIONIST.value)
    adm_h = login_headers(client, "adm@stay.local")
    rec_h = login_headers(client, "rec@stay.local")

    rt = client.post(
        "/api/v1/room-types",
        json={"hotel_id": 1, "name": "Standard", "max_adults": 2, "max_children": 0, "base_price": "100.00"},
        headers=adm_h,
    ).json()
    room = client.post(
        "/api/v1/rooms",
        json={"hotel_id": 1, "room_type_id": rt["id"], "room_number": "205", "floor_number": 2},
        headers=adm_h,
    ).json()

    ci = date.today().isoformat()
    co = (date.today() + timedelta(days=2)).isoformat()
    walkin = client.post(
        "/api/v1/receptionist/walk-in-bookings",
        json={
            "guest": {"first_name": "Zain", "last_name": "Tariq", "phone": "+1-555-0190"},
            "check_in_date": ci,
            "check_out_date": co,
            "adults": 1,
            "rooms": [{"room_id": room["id"], "adults": 1, "children": 0}],
        },
        headers=rec_h,
    )
    assert walkin.status_code == 201
    booking_id = walkin.json()["id"]
    grand_total = walkin.json()["grand_total"]

    checked_in = client.post(
        f"/api/v1/receptionist/check-in/{booking_id}",
        json={"verify_identity": True, "document_type": "passport", "document_number": "PK998877"},
        headers=rec_h,
    )
    assert checked_in.status_code == 200
    assert checked_in.json()["booking_status"] == "checked_in"

    checked_out = client.post(
        f"/api/v1/receptionist/check-out/{booking_id}",
        json={"payment_amount": grand_total, "payment_method": "cash"},
        headers=rec_h,
    )
    assert checked_out.status_code == 200, checked_out.text
    assert checked_out.json()["booking"]["booking_status"] == "checked_out"
    assert checked_out.json()["invoice"]["invoice_status"] == "paid"

    room_after = client.get(f"/api/v1/rooms/{room['id']}").json()
    assert room_after["operational_status"] == "dirty"

    hk_tasks = client.get("/api/v1/ops/housekeeping/tasks", headers=adm_h).json()
    assert any(t["room_id"] == room["id"] and t["task_status"] == "pending" for t in hk_tasks)
