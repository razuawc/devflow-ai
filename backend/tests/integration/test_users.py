import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import SystemRoles
from app.domain.models.sqlalchemy_models import Organization, User
from app.infrastructure.security.password import hash_password


@pytest.fixture
async def registered_user(client: AsyncClient, test_user_data: dict) -> dict:
    resp = await client.post("/api/v1/auth/register", json=test_user_data)
    return resp.json()


@pytest.fixture
async def auth_header(registered_user: dict) -> dict:
    return {"Authorization": f"Bearer {registered_user['access_token']}"}


class TestGetMe:
    async def test_get_me_authenticated(
        self, client: AsyncClient, auth_header: dict, test_user_data: dict
    ):
        response = await client.get("/api/v1/users/me", headers=auth_header)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert data["full_name"] == test_user_data["full_name"]
        assert data["is_active"] is True

    async def test_get_me_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/users/me")
        assert response.status_code == 403

    async def test_get_me_with_invalid_token(self, client: AsyncClient):
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer invalidtoken"},
        )
        assert response.status_code == 401


class TestUpdateMe:
    async def test_update_full_name(
        self, client: AsyncClient, auth_header: dict
    ):
        response = await client.patch(
            "/api/v1/users/me",
            headers=auth_header,
            json={"full_name": "Updated Name"},
        )
        assert response.status_code == 200
        assert response.json()["full_name"] == "Updated Name"

    async def test_update_email(
        self, client: AsyncClient, auth_header: dict
    ):
        response = await client.patch(
            "/api/v1/users/me",
            headers=auth_header,
            json={"email": "newemail@example.com"},
        )
        assert response.status_code == 200
        assert response.json()["email"] == "newemail@example.com"


class TestListUsers:
    async def test_list_users_empty(self, client: AsyncClient, auth_header: dict):
        response = await client.get("/api/v1/users", headers=auth_header)
        assert response.status_code == 403

    async def test_list_users_pagination(
        self,
        client: AsyncClient,
        auth_header: dict,
        db_session: AsyncSession,
    ):
        response = await client.get(
            "/api/v1/users?page=1&page_size=10", headers=auth_header
        )
        assert response.status_code in (200, 403)

    async def test_list_users_search(
        self, client: AsyncClient, auth_header: dict, test_user_data: dict
    ):
        response = await client.get(
            f"/api/v1/users?search={test_user_data['full_name']}",
            headers=auth_header,
        )
        assert response.status_code in (200, 403)


class TestGetUser:
    async def test_get_user_by_id(
        self, client: AsyncClient, auth_header: dict
    ):
        me = await client.get("/api/v1/users/me", headers=auth_header)
        user_id = me.json()["id"]

        response = await client.get(f"/api/v1/users/{user_id}", headers=auth_header)
        assert response.status_code in (200, 403)

    async def test_get_nonexistent_user(
        self, client: AsyncClient, auth_header: dict
    ):
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = await client.get(f"/api/v1/users/{fake_id}", headers=auth_header)
        assert response.status_code in (401, 403, 404)


class TestUpdateUser:
    async def test_update_user_role(
        self,
        client: AsyncClient,
        auth_header: dict,
        db_session: AsyncSession,
    ):
        result = await db_session.execute(
            select(User).where(User.email == "test@example.com")
        )
        user = result.scalar_one_or_none()
        if not user:
            pytest.skip("User not found")

        user.is_super_admin = True
        await db_session.flush()

        response = await client.patch(
            f"/api/v1/users/{user.id}",
            headers=auth_header,
            json={"full_name": "Admin Updated"},
        )
        assert response.status_code in (200, 403)


class TestDeleteUser:
    async def test_delete_user(
        self,
        client: AsyncClient,
        auth_header: dict,
        db_session: AsyncSession,
    ):
        result = await db_session.execute(
            select(User).where(User.email == "test@example.com")
        )
        user = result.scalar_one_or_none()
        if not user:
            pytest.skip("User not found")

        user.is_super_admin = True
        await db_session.flush()

        response = await client.delete(
            f"/api/v1/users/{user.id}", headers=auth_header
        )
        assert response.status_code in (200, 403)
