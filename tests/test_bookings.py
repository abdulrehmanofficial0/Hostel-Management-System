from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.constants import RoleName
from tests.conftest import create_user_with_role, login_headers


def _seed_single_room(client: TestClient, db: Session) -> tuple[int, dict, dict]:
    create_user_with_role(db, email="adm@bk.local", role_name=RoleName.SUPER_ADMIN.value)
    create_user_with_role(db, email="g1@bk.local", role_name=RoleName.CUSTOMER.value)
    create_user_with_role(db, email="g2@bk.local", role_name=RoleName.CUSTOMER.value)
    adm_h = login_headers(client, "adm@bk.local")
    g1_h = login_headers(client, "g1@bk.local")
    g2_h = login_headers(client, "g2@bk.local")

    rt = client.post(
        "/api/v1/room-types",
        json={"hotel_id": 1, "name": "Suite", "max_adults": 2, "max_children": 1, "base_price": "200.00"},
        headers=adm_h,
    ).json()
    room = client.post(
        "/api/v1/rooms",
        json={"hotel_id": 1, "room_type_id": rt["id"], "room_number": "301", "floor_number": 3},
        headers=adm_h,
    ).json()
    return room["id"], g1_h, g2_h


def test_booking_overlap_half_open_and_guest_isolation(client: TestClient, db: Session) -> None:
    room_id, g1_h, g2_h = _seed_single_room(client, db)
    d1 = date.today() + timedelta(days=5)
    d2 = d1 + timedelta(days=2)
    d3 = d2 + timedelta(days=2)

    b1 = client.post(
        "/api/v1/customer/bookings",
        json={
            "check_in_date": d1.isoformat(),
            "check_out_date": d2.isoformat(),
            "adults": 2,
            "rooms": [{"room_id": room_id, "adults": 2, "children": 0}],
        },
        headers=g1_h,
    )
    assert b1.status_code == 201, b1.text
    b1_id = b1.json()["id"]

    # Guest 2 cannot view Guest 1's booking
    assert client.get(f"/api/v1/bookings/{b1_id}", headers=g2_h).status_code == 403

    # Overlapping range must return 409 Conflict
    overlap = client.post(
        "/api/v1/customer/bookings",
        json={
            "check_in_date": (d1 + timedelta(days=1)).isoformat(),
            "check_out_date": d3.isoformat(),
            "adults": 1,
            "rooms": [{"room_id": room_id, "adults": 1, "children": 0}],
        },
        headers=g2_h,
    )
    assert overlap.status_code == 409

    # Half-open interval: checking in on d2 (checkout day of b1) must succeed!
    adjacent = client.post(
        "/api/v1/customer/bookings",
        json={
            "check_in_date": d2.isoformat(),
            "check_out_date": d3.isoformat(),
            "adults": 1,
            "rooms": [{"room_id": room_id, "adults": 1, "children": 0}],
        },
        headers=g2_h,
    )
    assert adjacent.status_code == 201


def test_concurrent_double_booking_prevented(client: TestClient, db: Session) -> None:
    room_id, g1_h, g2_h = _seed_single_room(client, db)
    ci = (date.today() + timedelta(days=10)).isoformat()
    co = (date.today() + timedelta(days=12)).isoformat()
    payload = {
        "check_in_date": ci,
        "check_out_date": co,
        "adults": 2,
        "rooms": [{"room_id": room_id, "adults": 2, "children": 0}],
    }

    def attempt(headers: dict) -> int:
        return client.post("/api/v1/customer/bookings", json=payload, headers=headers).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(attempt, [g1_h, g2_h]))

    assert sorted(statuses) == [201, 409]
