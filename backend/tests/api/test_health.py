import pytest
from httpx import AsyncClient


class TestHealthEndpoint:
    async def test_health_check(self, client: AsyncClient):
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data

    async def test_health_check_returns_version(self, client: AsyncClient):
        response = await client.get("/health")
        data = response.json()
        assert isinstance(data["version"], str)
        assert len(data["version"]) > 0

    async def test_health_check_method_not_allowed(self, client: AsyncClient):
        response = await client.post("/health")
        assert response.status_code == 405

    async def test_health_check_response_structure(self, client: AsyncClient):
        response = await client.get("/health")
        data = response.json()
        assert set(data.keys()) == {"status", "version"}
