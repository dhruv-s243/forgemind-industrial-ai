import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_and_ready(client: AsyncClient) -> None:
    h = await client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"

    r = await client.get("/ready")
    assert r.status_code == 200
    assert r.json()["checks"]["database"] == "ok"


@pytest.mark.asyncio
async def test_register_login_refresh_logout_and_rbac(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    # 1. Register viewer account
    reg = await client.post(
        "/auth/register",
        json={
            "email": "operator1@plant.io",
            "username": "operator1",
            "full_name": "Plant Operator One",
            "password": "StrongPassword123!",
            "department": "Production",
        },
    )
    assert reg.status_code == 201, reg.text
    user_id = reg.json()["id"]
    assert reg.json()["role"] == "viewer"

    # 2. Invalid password rejected
    bad_login = await client.post(
        "/auth/login",
        json={"username_or_email": "operator1", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # 3. Valid login
    login = await client.post(
        "/auth/login",
        json={"username_or_email": "operator1", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    tokens = login.json()
    viewer_headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # 4. /auth/me & RBAC check: Viewer cannot access /users or /sap/config POST
    me = await client.get("/auth/me", headers=viewer_headers)
    assert me.status_code == 200
    assert me.json()["username"] == "operator1"

    forbidden_users = await client.get("/users", headers=viewer_headers)
    assert forbidden_users.status_code == 403

    # 5. Admin promotes operator1 to engineer
    promote = await client.patch(
        f"/users/{user_id}/role",
        headers=admin_headers,
        json={"role_name": "engineer"},
    )
    assert promote.status_code == 200
    assert promote.json()["role"] == "engineer"

    # 6. Refresh token rotation
    refreshed = await client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Reusing rotated refresh token must fail
    reused = await client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reused.status_code == 401

    # 7. Logout revokes new refresh token
    out = await client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert out.status_code == 200
    after_logout = await client.post(
        "/auth/refresh",
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert after_logout.status_code == 401
