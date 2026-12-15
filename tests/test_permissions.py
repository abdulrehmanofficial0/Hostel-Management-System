from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.constants import RoleName
from tests.conftest import create_user_with_role, login_headers


def test_rbac_role_isolation(client: TestClient, db: Session) -> None:
    create_user_with_role(db, email="hk@test.local", role_name=RoleName.HOUSEKEEPING.value)
    create_user_with_role(db, email="acc@test.local", role_name=RoleName.ACCOUNTANT.value)
    create_user_with_role(db, email="admin@test.local", role_name=RoleName.SUPER_ADMIN.value)

    hk_headers = login_headers(client, "hk@test.local")
    acc_headers = login_headers(client, "acc@test.local")
    admin_headers = login_headers(client, "admin@test.local")

    # Housekeeping cannot access accountant endpoints
    res = client.get("/api/v1/accountant/dashboard", headers=hk_headers)
    assert res.status_code == 403

    # Accountant cannot modify room operational status without permission
    res_room = client.patch(
        "/api/v1/rooms/1/status",
        json={"operational_status": "dirty"},
        headers=acc_headers,
    )
    assert res_room.status_code == 403

    # Unauthenticated blocked
    assert client.get("/api/v1/admin/users").status_code == 401

    # Super admin succeeds
    assert client.get("/api/v1/admin/users", headers=admin_headers).status_code == 200
