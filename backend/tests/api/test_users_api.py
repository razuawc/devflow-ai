import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.sqlalchemy_models import User
from app.infrastructure.security.password import hash_password


@pytest.fixture
async def setup_user(client: AsyncClient, db_session: AsyncSession) -> dict:
    user = User(
        email="apitest@example.com",
        hashed_password=hash_password("TestPass123!@#"),
        full_name="API Test User",
        role="customer",
        is_active=True,
        is_super_admin=True,
        email_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.commit()

    from app.infrastructure.security.jwt import create_access_token

    token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role, "email": user.email},
    )
    return {"token": token, "user_id": str(user.id), "user": user}


class TestListUsersEndpoint:
    async def test_list_users_super_admin(
        self, client: AsyncClient, setup_user: dict
    ):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.get("/api/v1/users", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert "total_pages" in data

    async def test_list_users_pagination(
        self, client: AsyncClient, setup_user: dict
    ):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.get(
            "/api/v1/users?page=1&page_size=5", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == 5

    async def test_list_users_search(
        self, client: AsyncClient, setup_user: dict
    ):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.get(
            "/api/v1/users?search=API Test", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) > 0

    async def test_list_users_unauthorized(self, client: AsyncClient):
        response = await client.get("/api/v1/users")
        assert response.status_code == 403


class TestGetUserEndpoint:
    async def test_get_user_by_id(self, client: AsyncClient, setup_user: dict):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.get(
            f"/api/v1/users/{setup_user['user_id']}", headers=headers
        )
        assert response.status_code == 200
        assert response.json()["email"] == "apitest@example.com"

    async def test_get_user_not_found(self, client: AsyncClient, setup_user: dict):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.get(
            "/api/v1/users/00000000-0000-0000-0000-000000000000",
            headers=headers,
        )
        assert response.status_code == 404


class TestUpdateUserEndpoint:
    async def test_update_user(self, client: AsyncClient, setup_user: dict):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.patch(
            f"/api/v1/users/{setup_user['user_id']}",
            headers=headers,
            json={"full_name": "Updated API User"},
        )
        assert response.status_code == 200
        assert response.json()["full_name"] == "Updated API User"

    async def test_update_user_email_conflict(
        self, client: AsyncClient, setup_user: dict, db_session: AsyncSession
    ):
        existing = User(
            email="conflict@example.com",
            hashed_password=hash_password("Pass123!@#test"),
            full_name="Conflict User",
            role="customer",
            is_active=True,
            email_verified=True,
        )
        db_session.add(existing)
        await db_session.flush()
        await db_session.commit()

        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.patch(
            f"/api/v1/users/{setup_user['user_id']}",
            headers=headers,
            json={"email": existing.email},
        )
        assert response.status_code in (200, 409)


class TestDeleteUserEndpoint:
    async def test_delete_user(self, client: AsyncClient, setup_user: dict):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.delete(
            f"/api/v1/users/{setup_user['user_id']}", headers=headers
        )
        assert response.status_code == 200
        assert "successfully" in response.json()["message"]

    async def test_delete_nonexistent_user(
        self, client: AsyncClient, setup_user: dict
    ):
        headers = {"Authorization": f"Bearer {setup_user['token']}"}
        response = await client.delete(
            "/api/v1/users/00000000-0000-0000-0000-000000000000",
            headers=headers,
        )
        assert response.status_code == 404
