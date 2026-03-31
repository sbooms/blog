import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import hash_password
from app.models.models import CollectedData, FinalOutput, ProcessedData, User


@pytest.fixture
async def auth_cookies(client: AsyncClient, db_session: AsyncSession):
    user = User(username="admin", password_hash=hash_password("admin123"))
    db_session.add(user)
    await db_session.commit()
    resp = await client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    return resp.cookies


@pytest.fixture
async def sample_output(db_session: AsyncSession) -> FinalOutput:
    cd = CollectedData(source_type="manual_url", raw_content="Test", status="processed")
    db_session.add(cd)
    await db_session.flush()

    pd = ProcessedData(collected_data_id=cd.id, draft_content="Draft", processing_mode="manual", status="completed")
    db_session.add(pd)
    await db_session.flush()

    fo = FinalOutput(
        processed_data_id=pd.id,
        platform="naver",
        final_content="Final naver blog content here",
        format="text",
        status="completed",
    )
    db_session.add(fo)
    await db_session.commit()
    await db_session.refresh(fo)
    return fo


async def test_list_outputs_empty(client: AsyncClient, auth_cookies):
    response = await client.get("/api/output", cookies=auth_cookies)
    assert response.status_code == 200
    assert response.json()["total"] == 0


async def test_get_output_detail(client: AsyncClient, auth_cookies, sample_output):
    response = await client.get(f"/api/output/{sample_output.id}", cookies=auth_cookies)
    assert response.status_code == 200
    data = response.json()
    assert data["platform"] == "naver"
    assert data["format"] == "text"
    assert "Final naver" in data["final_content"]


async def test_get_clipboard(client: AsyncClient, auth_cookies, sample_output):
    response = await client.get(f"/api/output/{sample_output.id}/clipboard", cookies=auth_cookies)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "Final naver" in response.text


async def test_delete_output(client: AsyncClient, auth_cookies, sample_output):
    response = await client.delete(f"/api/output/{sample_output.id}", cookies=auth_cookies)
    assert response.status_code == 204

    response = await client.get(f"/api/output/{sample_output.id}", cookies=auth_cookies)
    assert response.status_code == 404


async def test_list_outputs_filter_platform(client: AsyncClient, auth_cookies, sample_output):
    response = await client.get("/api/output?platform=naver", cookies=auth_cookies)
    assert response.status_code == 200
    assert response.json()["total"] == 1

    response = await client.get("/api/output?platform=tistory", cookies=auth_cookies)
    assert response.status_code == 200
    assert response.json()["total"] == 0
