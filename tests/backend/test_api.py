"""
tests/backend/test_api.py
Basic API tests using pytest + httpx
Run: pytest tests/ -v
"""
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_health():
    """Backend must return healthy status."""
    async with AsyncClient(base_url="http://localhost:8000") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

@pytest.mark.asyncio
async def test_create_user():
    async with AsyncClient(base_url="http://localhost:8000") as client:
        response = await client.post("/api/v1/users/", json={
            "name": "Test Parent",
            "role": "parent",
            "age": 35,
        })
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Parent"
    assert data["role"] == "parent"
