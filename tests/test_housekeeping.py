from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.constants import RoleName
from tests.conftest import create_user_with_role, login_headers


def test_housekeeping_inspection_gating_and_restaurant_folio_posting(
    client: TestClient, db: Session
) -> None:
    create_user_with_role(db, email="adm@ops.local", role_name=RoleName.SUPER_ADMIN.value)
    create_user_with_role(db, email="hk@ops.local", role_name=RoleName.HOUSEKEEPING.value)
    create_user_with_role(db, email="res@ops.local", role_name=RoleName.RESTAURANT.value)
    create_user_with_role(db, email="rec@ops.local", role_name=RoleName.RECEPTIONIST.value)

    adm_h = login_headers(client, "adm@ops.local")
    hk_h = login_headers(client, "hk@ops.local")
    res_h = login_headers(client, "res@ops.local")
    rec_h = login_headers(client, "rec@ops.local")

    rt = client.post(
        "/api/v1/room-types",
        json={"hotel_id": 1, "name": "Deluxe", "max_adults": 2, "max_children": 1, "base_price": "180.00"},
        headers=adm_h,
    ).json()
    room = client.post(
        "/api/v1/rooms",
        json={"hotel_id": 1, "room_type_id": rt["id"], "room_number": "401", "floor_number": 4},
        headers=adm_h,
    ).json()

    # Check in guest and test restaurant order posting to folio
    ci = date.today().isoformat()
    co = (date.today() + timedelta(days=1)).isoformat()
    bk = client.post(
        "/api/v1/receptionist/walk-in-bookings",
        json={
            "guest": {"first_name": "Nadia", "last_name": "Malik", "phone": "+1-555-0155"},
            "check_in_date": ci,
            "check_out_date": co,
            "adults": 1,
            "rooms": [{"room_id": room["id"], "adults": 1, "children": 0}],
        },
        headers=rec_h,
    ).json()
    client.post(f"/api/v1/receptionist/check-in/{bk['id']}", json={}, headers=rec_h)

    cat = client.post(
        "/api/v1/dining/menu/categories",
        json={"hotel_id": 1, "name": "Mains"},
        headers=res_h,
    ).json()
    item = client.post(
        "/api/v1/restaurant/menu",
        json={"category_id": cat["id"], "name": "Club Sandwich", "price": "15.00"},
        headers=res_h,
    ).json()
    order = client.post(
        "/api/v1/restaurant/orders",
        json={
            "order_type": "room_service",
            "room_id": room["id"],
            "booking_id": bk["id"],
            "items": [{"menu_item_id": item["id"], "quantity": 2}],
        },
        headers=res_h,
    ).json()
    posted = client.post(
        f"/api/v1/restaurant/orders/{order['id']}/post-to-folio",
        headers=res_h,
    )
    assert posted.status_code == 200
    assert posted.json()["posted_to_folio"] is True

    # Checkout transitions room to dirty and creates housekeeping task
    folio = client.get(f"/api/v1/invoices/folio/{bk['id']}", headers=rec_h).json()
    client.post(
        f"/api/v1/receptionist/check-out/{bk['id']}",
        json={"payment_amount": folio["balance"], "payment_method": "card"},
        headers=rec_h,
    )

    tasks = client.get("/api/v1/housekeeping/tasks", headers=hk_h).json()
    task_id = tasks[0]["id"]
    client.post(f"/api/v1/housekeeping/tasks/{task_id}/complete", headers=hk_h)

    # Room stays 'cleaning'/'dirty' (not 'available') until inspection passes
    room_mid = client.get(f"/api/v1/rooms/{room['id']}").json()
    assert room_mid["operational_status"] != "available"

    client.post(
        f"/api/v1/housekeeping/rooms/{room['id']}/inspection",
        json={"task_id": task_id, "inspection_status": "passed"},
        headers=hk_h,
    )
    room_final = client.get(f"/api/v1/rooms/{room['id']}").json()
    assert room_final["operational_status"] == "available"
