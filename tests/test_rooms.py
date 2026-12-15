from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.constants import RoleName
from tests.conftest import create_user_with_role, login_headers


def test_room_creation_and_half_open_availability(client: TestClient, db: Session) -> None:
    create_user_with_role(db, email="admin@rooms.local", role_name=RoleName.SUPER_ADMIN.value)
    headers = login_headers(client, "admin@rooms.local")

    rt = client.post(
        "/api/v1/room-types",
        json={
            "hotel_id": 1,
            "name": "Deluxe King",
            "description": "King bed",
            "max_adults": 2,
            "max_children": 1,
            "base_price": "150.00",
        },
        headers=headers,
    )
    assert rt.status_code == 201
    rt_id = rt.json()["id"]

    r1 = client.post(
        "/api/v1/rooms",
        json={"hotel_id": 1, "room_type_id": rt_id, "room_number": "101", "floor_number": 1},
        headers=headers,
    )
    r2 = client.post(
        "/api/v1/rooms",
        json={
            "hotel_id": 1,
            "room_type_id": rt_id,
            "room_number": "102",
            "floor_number": 1,
            "operational_status": "out_of_service",
        },
        headers=headers,
    )
    assert r1.status_code == 201 and r2.status_code == 201

    ci = (date.today() + timedelta(days=2)).isoformat()
    co = (date.today() + timedelta(days=4)).isoformat()
    avail = client.get(
        f"/api/v1/rooms/availability?check_in_date={ci}&check_out_date={co}&adults=2"
    )
    assert avail.status_code == 200
    room_numbers = [row["room"]["room_number"] for row in avail.json()]
    assert "101" in room_numbers
    assert "102" not in room_numbers
