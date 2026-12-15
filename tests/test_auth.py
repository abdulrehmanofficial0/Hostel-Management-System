from fastapi.testclient import TestClient


def test_register_login_refresh_and_logout(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Sara Ali",
            "email": "sara@example.com",
            "phone": "+1-555-0144",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201, reg.text
    tokens = reg.json()
    assert tokens["user"]["email"] == "sara@example.com"
    assert "customer" in tokens["user"]["roles"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "sara@example.com"

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Reusing rotated refresh token must fail
    reused = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reused.status_code == 401

    logout = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout.status_code == 200


def test_forgot_and_reset_password(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bilal Raza",
            "email": "bilal@example.com",
            "password": "OldPassword123!",
        },
    )
    forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "bilal@example.com"},
    )
    assert forgot.status_code == 200
    reset_token = forgot.json()["dev_reset_token"]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword123!"},
    )
    assert reset.status_code == 200

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "bilal@example.com", "password": "OldPassword123!"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "bilal@example.com", "password": "NewPassword123!"},
    )
    assert good_login.status_code == 200
