import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import hash_password
from app.models.models import CollectedData, User


@pytest.fixture
async def auth_cookies(client: AsyncClient, db_session: AsyncSession):
    user = User(username="admin", password_hash=hash_password("admin123"))
    db_session.add(user)
    await db_session.commit()
    resp = await client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    return resp.cookies


@pytest.fixture
async def sample_collected(db_session: AsyncSession) -> CollectedData:
    item = CollectedData(
        source_type="manual_url",
        source_url="https://example.com",
        raw_content="Test content for testing purposes",
        status="pending",
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)
    return item


async def test_list_collection_unauthenticated(client: AsyncClient):
    response = await client.get("/api/collection")
    assert response.status_code == 401


async def test_list_collection_empty(client: AsyncClient, auth_cookies):
    response = await client.get("/api/collection", cookies=auth_cookies)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


async def test_get_collection_detail(client: AsyncClient, auth_cookies, sample_collected):
    response = await client.get(f"/api/collection/{sample_collected.id}", cookies=auth_cookies)
    assert response.status_code == 200
    data = response.json()
    assert data["source_type"] == "manual_url"
    assert data["raw_content"] == "Test content for testing purposes"


async def test_get_collection_not_found(client: AsyncClient, auth_cookies):
    response = await client.get("/api/collection/9999", cookies=auth_cookies)
    assert response.status_code == 404


async def test_delete_collection(client: AsyncClient, auth_cookies, sample_collected):
    response = await client.delete(f"/api/collection/{sample_collected.id}", cookies=auth_cookies)
    assert response.status_code == 204

    response = await client.get(f"/api/collection/{sample_collected.id}", cookies=auth_cookies)
    assert response.status_code == 404


async def test_confirm_scenario(client: AsyncClient, auth_cookies, db_session: AsyncSession):
    item = CollectedData(source_type="scenario", raw_content="Test scenario", status="pending")
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    response = await client.post(f"/api/collection/{item.id}/confirm", cookies=auth_cookies)
    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"


async def test_confirm_non_scenario_fails(client: AsyncClient, auth_cookies, sample_collected):
    response = await client.post(f"/api/collection/{sample_collected.id}/confirm", cookies=auth_cookies)
    assert response.status_code == 422
