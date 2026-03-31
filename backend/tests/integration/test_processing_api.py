import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import hash_password
from app.models.models import CollectedData, ProcessedData, User


@pytest.fixture
async def auth_cookies(client: AsyncClient, db_session: AsyncSession):
    user = User(username="admin", password_hash=hash_password("admin123"))
    db_session.add(user)
    await db_session.commit()
    resp = await client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    return resp.cookies


@pytest.fixture
async def sample_processed(db_session: AsyncSession) -> ProcessedData:
    cd = CollectedData(source_type="manual_url", raw_content="Test", status="processed")
    db_session.add(cd)
    await db_session.flush()

    pd = ProcessedData(
        collected_data_id=cd.id,
        draft_content="This is a test draft content for testing purposes.",
        processing_mode="manual",
        status="pending",
    )
    db_session.add(pd)
    await db_session.commit()
    await db_session.refresh(pd)
    return pd


async def test_list_processing_empty(client: AsyncClient, auth_cookies):
    response = await client.get("/api/processing", cookies=auth_cookies)
    assert response.status_code == 200
    assert response.json()["total"] == 0


async def test_get_processing_detail(client: AsyncClient, auth_cookies, sample_processed):
    response = await client.get(f"/api/processing/{sample_processed.id}", cookies=auth_cookies)
    assert response.status_code == 200
    data = response.json()
    assert data["processing_mode"] == "manual"
    assert "test draft" in data["draft_content"].lower()


async def test_update_draft(client: AsyncClient, auth_cookies, sample_processed):
    response = await client.put(
        f"/api/processing/{sample_processed.id}",
        json={"draft_content": "Updated draft content"},
        cookies=auth_cookies,
    )
    assert response.status_code == 200
    assert response.json()["draft_content"] == "Updated draft content"


async def test_update_draft_while_processing(client: AsyncClient, auth_cookies, db_session: AsyncSession, sample_processed):
    sample_processed.status = "processing"
    await db_session.commit()

    response = await client.put(
        f"/api/processing/{sample_processed.id}",
        json={"draft_content": "Should fail"},
        cookies=auth_cookies,
    )
    assert response.status_code == 422


async def test_delete_processing(client: AsyncClient, auth_cookies, sample_processed):
    response = await client.delete(f"/api/processing/{sample_processed.id}", cookies=auth_cookies)
    assert response.status_code == 204

    response = await client.get(f"/api/processing/{sample_processed.id}", cookies=auth_cookies)
    assert response.status_code == 404


async def test_get_processing_not_found(client: AsyncClient, auth_cookies):
    response = await client.get("/api/processing/9999", cookies=auth_cookies)
    assert response.status_code == 404
