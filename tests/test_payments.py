from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.constants import RoleName
from tests.conftest import create_user_with_role, login_headers


def test_partial_payment_refund_limit_and_reconcile(
    client: TestClient, db: Session
) -> None:
    create_user_with_role(db, email="adm@pay.local", role_name=RoleName.SUPER_ADMIN.value)
    create_user_with_role(db, email="rec@pay.local", role_name=RoleName.RECEPTIONIST.value)
    create_user_with_role(db, email="mgr@pay.local", role_name=RoleName.HOTEL_MANAGER.value)
    create_user_with_role(db, email="acc@pay.local", role_name=RoleName.ACCOUNTANT.value)

    adm_h = login_headers(client, "adm@pay.local")
    rec_h = login_headers(client, "rec@pay.local")
    mgr_h = login_headers(client, "mgr@pay.local")
    acc_h = login_headers(client, "acc@pay.local")

    rt = client.post(
        "/api/v1/room-types",
        json={"hotel_id": 1, "name": "Double", "max_adults": 2, "max_children": 0, "base_price": "100.00"},
        headers=adm_h,
    ).json()
    room = client.post(
        "/api/v1/rooms",
        json={"hotel_id": 1, "room_type_id": rt["id"], "room_number": "109", "floor_number": 1},
        headers=adm_h,
    ).json()

    ci = date.today().isoformat()
    co = (date.today() + timedelta(days=1)).isoformat()
    booking = client.post(
        "/api/v1/receptionist/walk-in-bookings",
        json={
            "guest": {"first_name": "Omar", "last_name": "Farooq", "phone": "+1-555-0188"},
            "check_in_date": ci,
            "check_out_date": co,
            "adults": 1,
            "rooms": [{"room_id": room["id"], "adults": 1, "children": 0}],
        },
        headers=rec_h,
    ).json()
    client.post(f"/api/v1/receptionist/check-in/{booking['id']}", json={}, headers=rec_h)
    folio = client.get(f"/api/v1/invoices/folio/{booking['id']}", headers=rec_h).json()

    p1 = client.post(
        "/api/v1/payments",
        json={"folio_id": folio["id"], "amount": "50.00", "method": "card"},
        headers=rec_h,
    )
    assert p1.status_code == 201
    pay_id = p1.json()["id"]

    # Over-refund beyond settled amount (50.00) must fail
    bad_ref = client.post(
        "/api/v1/refunds",
        json={"payment_id": pay_id, "amount": "80.00", "reason": "Overclaim"},
        headers=rec_h,
    )
    assert bad_ref.status_code == 422

    ref = client.post(
        "/api/v1/refunds",
        json={"payment_id": pay_id, "amount": "20.00", "reason": "Service goodwill"},
        headers=rec_h,
    )
    assert ref.status_code == 201

    app_ref = client.post(
        f"/api/v1/manager/refunds/{ref.json()['id']}/approve",
        json={"approve": True},
        headers=mgr_h,
    )
    assert app_ref.status_code == 200
    assert app_ref.json()["refund_status"] == "processed"

    rec_pay = client.post(f"/api/v1/accountant/payments/{pay_id}/reconcile", headers=acc_h)
    assert rec_pay.status_code == 200
    assert rec_pay.json()["is_reconciled"] is True
