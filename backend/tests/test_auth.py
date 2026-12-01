"""Authentication, session rotation, and privacy consent tests."""

from httpx import AsyncClient


async def test_register_login_me_refresh_and_logout(client: AsyncClient) -> None:
    # Register
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "ada@example.com",
            "password": "StrongPassword123!",
            "full_name": "Ada Lovelace",
            "persona": "developer",
        },
    )
    assert reg.status_code == 201
    reg_body = reg.json()
    assert reg_body["user"]["email"] == "ada@example.com"
    assert "access_token" in reg_body

    # Duplicate email returns 409 Conflict
    dup = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "ada@example.com",
            "password": "StrongPassword123!",
            "full_name": "Ada Duplicate",
        },
    )
    assert dup.status_code == 409

    # Protected /users/me without token -> 401
    unauth = await client.get("/api/v1/users/me")
    assert unauth.status_code == 401

    # Login
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # /users/me succeeds and update_me persists preferences
    me = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Ada Lovelace"

    patched = await client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"theme_preference": "light", "preferred_language": "es"},
    )
    assert patched.status_code == 200
    assert patched.json()["theme_preference"] == "light"

    # Privacy consents default voice_audio_recording to False
    consents = await client.get(
        "/api/v1/privacy/consents", headers={"Authorization": f"Bearer {token}"}
    )
    assert consents.status_code == 200
    consent_map = {c["consent_type"]: c["granted"] for c in consents.json()}
    assert consent_map["voice_audio_recording"] is False

    # Refresh token rotation works via cookie
    refreshed = await client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()

    # Logout clears cookie and revokes token
    logged_out = await client.post("/api/v1/auth/logout")
    assert logged_out.status_code == 204
    refreshed_after_logout = await client.post("/api/v1/auth/refresh")
    assert refreshed_after_logout.status_code == 401
