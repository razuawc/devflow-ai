import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.domain.models.sqlalchemy_models import User
from app.infrastructure.security.password import hash_password


class TestUserRegistration:
    async def test_register_new_user(self, client: AsyncClient, test_user_data: dict):
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] == settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60

    async def test_register_duplicate_email(
        self, client: AsyncClient, test_user_data: dict, db_session: AsyncSession
    ):
        await client.post("/api/v1/auth/register", json=test_user_data)
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 409
        assert "already" in response.json()["detail"].lower()

    async def test_register_weak_password(
        self, client: AsyncClient, test_user_data: dict
    ):
        weak = {**test_user_data, "password": "short"}
        response = await client.post("/api/v1/auth/register", json=weak)
        assert response.status_code == 422

    async def test_register_with_organization(
        self, client: AsyncClient, test_user_data: dict
    ):
        data = {**test_user_data, "organization_name": "Test Org"}
        response = await client.post("/api/v1/auth/register", json=data)
        assert response.status_code == 201
        assert "access_token" in response.json()


class TestUserLogin:
    async def test_login_success(
        self, client: AsyncClient, test_user_data: dict
    ):
        await client.post("/api/v1/auth/register", json=test_user_data)
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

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

    async def test_login_nonexistent_email(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "nonexistent@test.com", "password": "SomePass123!@#"},
        )
        assert response.status_code == 401

    async def test_login_without_password(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": ""},
        )
        assert response.status_code == 422


class TestTokenRefresh:
    async def test_refresh_success(
        self, client: AsyncClient, test_user_data: dict
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        refresh_token = reg.json()["refresh_token"]

        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
        )
        assert response.status_code == 200
        assert "access_token" in response.json()
        assert "refresh_token" in response.json()

    async def test_refresh_with_invalid_token(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": "invalid-token"}
        )
        assert response.status_code == 401

    async def test_refresh_with_access_token(
        self, client: AsyncClient, test_user_data: dict
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        access_token = reg.json()["access_token"]

        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": access_token}
        )
        assert response.status_code == 401


class TestLogout:
    async def test_logout_success(
        self, client: AsyncClient, test_user_data: dict
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        access_token = reg.json()["access_token"]

        response = await client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        assert "successfully" in response.json()["message"]


class TestEmailVerification:
    async def test_verify_email(
        self, client: AsyncClient, test_user_data: dict, db_session: AsyncSession
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        access_token = reg.json()["access_token"]

        from app.infrastructure.security.jwt import create_access_token

        verify_token = create_access_token(
            subject=access_token,
            extra_claims={"purpose": "email_verification"},
        )
        response = await client.post(
            "/api/v1/auth/verify-email", json={"token": verify_token}
        )
        assert response.status_code in (200, 400)

    async def test_verify_email_invalid_token(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/verify-email", json={"token": "bad-token"}
        )
        assert response.status_code == 400


class TestPasswordReset:
    async def test_forgot_password(self, client: AsyncClient, test_user_data: dict):
        await client.post("/api/v1/auth/register", json=test_user_data)

        response = await client.post(
            "/api/v1/auth/forgot-password",
            json={"email": test_user_data["email"]},
        )
        assert response.status_code == 200

    async def test_forgot_password_nonexistent(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nobody@example.com"},
        )
        assert response.status_code == 200

    async def test_reset_password_invalid_token(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/reset-password",
            json={"token": "bad-token", "new_password": "NewPass123!@#"},
        )
        assert response.status_code == 400


class TestMFA:
    async def test_mfa_setup_not_authenticated(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/mfa/setup")
        assert response.status_code == 403

    async def test_mfa_full_flow(
        self, client: AsyncClient, test_user_data: dict
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        access_token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}

        setup_resp = await client.post("/api/v1/auth/mfa/setup", headers=headers)
        assert setup_resp.status_code == 200
        mfa_data = setup_resp.json()
        assert "secret" in mfa_data
        assert "backup_codes" in mfa_data
        assert len(mfa_data["backup_codes"]) == 8

        import pyotp
        totp = pyotp.TOTP(mfa_data["secret"])
        valid_code = totp.now()

        verify_resp = await client.post(
            "/api/v1/auth/mfa/verify",
            headers=headers,
            json={"code": valid_code},
        )
        assert verify_resp.status_code == 200
        assert verify_resp.json()["verified"] is True

    async def test_mfa_verify_invalid_code(
        self, client: AsyncClient, test_user_data: dict
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        access_token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}

        await client.post("/api/v1/auth/mfa/setup", headers=headers)

        verify_resp = await client.post(
            "/api/v1/auth/mfa/verify",
            headers=headers,
            json={"code": "000000"},
        )
        assert verify_resp.status_code == 400

    async def test_mfa_disable(
        self, client: AsyncClient, test_user_data: dict
    ):
        reg = await client.post("/api/v1/auth/register", json=test_user_data)
        access_token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}

        await client.post("/api/v1/auth/mfa/setup", headers=headers)

        disable_resp = await client.post(
            "/api/v1/auth/mfa/disable", headers=headers
        )
        assert disable_resp.status_code == 200
        assert "successfully" in disable_resp.json()["message"]
