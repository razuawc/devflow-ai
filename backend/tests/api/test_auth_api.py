import pytest
from httpx import AsyncClient


class TestRegisterEndpoint:
    async def test_register_success(self, client: AsyncClient, test_user_data: dict):
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 201
        body = response.json()
        assert "access_token" in body
        assert "refresh_token" in body
        assert body["token_type"] == "bearer"
        assert isinstance(body["expires_in"], int)

    async def test_register_missing_email(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={"password": "StrongPass123!@#", "full_name": "No Email"},
        )
        assert response.status_code == 422

    async def test_register_missing_password(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "test@example.com", "full_name": "No Pass"},
        )
        assert response.status_code == 422

    async def test_register_invalid_email(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "password": "StrongPass123!@#",
            },
        )
        assert response.status_code == 422

    async def test_register_duplicate(self, client: AsyncClient, test_user_data: dict):
        await client.post("/api/v1/auth/register", json=test_user_data)
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 409

    async def test_register_with_org(self, client: AsyncClient, test_user_data: dict):
        data = {**test_user_data, "organization_name": "My Startup"}
        response = await client.post("/api/v1/auth/register", json=data)
        assert response.status_code == 201


class TestLoginEndpoint:
    async def test_login_success(self, client: AsyncClient, test_user_data: dict):
        await client.post("/api/v1/auth/register", json=test_user_data)
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert "refresh_token" in body

    async def test_login_wrong_password(
        self, client: AsyncClient, test_user_data: dict
    ):
        await client.post("/api/v1/auth/register", json=test_user_data)
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": "WrongPassword1!@#",
            },
        )
        assert response.status_code == 401
        assert "invalid" in response.json()["detail"].lower()

    async def test_login_nonexistent(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "ghost@example.com",
                "password": "SomePass123!@#",
            },
        )
        assert response.status_code == 401

    async def test_login_missing_fields(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login", json={"email": "test@example.com"}
        )
        assert response.status_code == 422

    async def test_login_empty_body(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/login", json={})
        assert response.status_code == 422


class TestRefreshEndpoint:
    async def test_refresh_success(self, client: AsyncClient, test_user_data: dict):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        refresh_token = reg.json()["refresh_token"]

        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
        )
        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert body["refresh_token"] != refresh_token

    async def test_refresh_expired_token(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": "expired.token.here"}
        )
        assert response.status_code == 401

    async def test_refresh_revoked_token(
        self, client: AsyncClient, test_user_data: dict
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        refresh_token = reg.json()["refresh_token"]

        await client.post(
            "/api/v1/auth/logout",
            headers={
                "Authorization": f"Bearer {reg.json()['access_token']}"
            },
        )

        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
        )
        assert response.status_code == 401


class TestLogoutEndpoint:
    async def test_logout_success(self, client: AsyncClient, test_user_data: dict):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        response = await client.post(
            "/api/v1/auth/logout",
            headers={
                "Authorization": f"Bearer {reg.json()['access_token']}"
            },
        )
        assert response.status_code == 200
        assert response.json()["message"] == "Logged out successfully"

    async def test_logout_no_token(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/logout")
        assert response.status_code == 200

    async def test_logout_invalid_token(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": "Bearer invalid"},
        )
        assert response.status_code == 200


class TestMeEndpointViaAuth:
    async def test_me_authenticated(self, client: AsyncClient, test_user_data: dict):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        token = reg.json()["access_token"]

        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["email"] == test_user_data["email"]

    async def test_me_no_token(self, client: AsyncClient):
        response = await client.get("/api/v1/users/me")
        assert response.status_code == 403

    async def test_me_invalid_token(self, client: AsyncClient):
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer bad.token.here"},
        )
        assert response.status_code == 401
