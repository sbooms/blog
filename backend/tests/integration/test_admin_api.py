import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import hash_password
from app.models.models import PromptTemplate, ScheduleConfig, SystemSetting, User


@pytest.fixture
async def auth_cookies(client: AsyncClient, db_session: AsyncSession):
    user = User(username="admin", password_hash=hash_password("admin123"))
    db_session.add(user)
    await db_session.commit()
    resp = await client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    return resp.cookies


async def test_dashboard(client: AsyncClient, auth_cookies):
    response = await client.get("/api/admin/dashboard", cookies=auth_cookies)
    assert response.status_code == 200
    data = response.json()
    assert "stage_counts" in data
    assert "today_counts" in data
    assert "weekly_trend" in data
    assert len(data["weekly_trend"]) == 7


async def test_settings_crud(client: AsyncClient, auth_cookies):
    # Create/update
    response = await client.put(
        "/api/admin/settings/test_key",
        json={"value": "test_value"},
        cookies=auth_cookies,
    )
    assert response.status_code == 200
    assert response.json()["key"] == "test_key"

    # List
    response = await client.get("/api/admin/settings", cookies=auth_cookies)
    assert response.status_code == 200
    keys = [s["key"] for s in response.json()]
    assert "test_key" in keys


async def test_settings_masking(client: AsyncClient, auth_cookies):
    await client.put(
        "/api/admin/settings/gemini_api_key",
        json={"value": "sk-1234567890abcdef"},
        cookies=auth_cookies,
    )
    response = await client.get("/api/admin/settings", cookies=auth_cookies)
    for s in response.json():
        if s["key"] == "gemini_api_key":
            assert s["value"].startswith("****")
            assert s["value"].endswith("cdef")


async def test_prompts_crud(client: AsyncClient, auth_cookies):
    # Create
    response = await client.post(
        "/api/admin/prompts",
        json={"name": "test_prompt", "template_text": "Hello {name}", "category": "collection"},
        cookies=auth_cookies,
    )
    assert response.status_code == 201
    prompt_id = response.json()["id"]

    # List
    response = await client.get("/api/admin/prompts", cookies=auth_cookies)
    assert response.status_code == 200
    assert any(p["name"] == "test_prompt" for p in response.json())

    # Update
    response = await client.put(
        f"/api/admin/prompts/{prompt_id}",
        json={"template_text": "Updated {name}"},
        cookies=auth_cookies,
    )
    assert response.status_code == 200
    assert response.json()["template_text"] == "Updated {name}"

    # Delete
    response = await client.delete(f"/api/admin/prompts/{prompt_id}", cookies=auth_cookies)
    assert response.status_code == 204


async def test_delete_seed_template_fails(client: AsyncClient, auth_cookies, db_session: AsyncSession):
    template = PromptTemplate(name="summarize_url", template_text="test", category="collection")
    db_session.add(template)
    await db_session.commit()
    await db_session.refresh(template)

    response = await client.delete(f"/api/admin/prompts/{template.id}", cookies=auth_cookies)
    assert response.status_code == 422


async def test_schedules_list(client: AsyncClient, auth_cookies, db_session: AsyncSession):
    config = ScheduleConfig(task_type="auto_collection_sns", cron_expression="0 9 * * *", enabled=False)
    db_session.add(config)
    await db_session.commit()

    response = await client.get("/api/admin/schedules", cookies=auth_cookies)
    assert response.status_code == 200
    assert len(response.json()) >= 1


async def test_schedule_update(client: AsyncClient, auth_cookies, db_session: AsyncSession):
    config = ScheduleConfig(task_type="auto_collection_trend", cron_expression="0 8 * * *", enabled=False)
    db_session.add(config)
    await db_session.commit()
    await db_session.refresh(config)

    response = await client.put(
        f"/api/admin/schedules/{config.id}",
        json={"cron_expression": "30 9 * * *", "enabled": False},
        cookies=auth_cookies,
    )
    assert response.status_code == 200
    assert response.json()["cron_expression"] == "30 9 * * *"


async def test_schedule_invalid_cron(client: AsyncClient, auth_cookies, db_session: AsyncSession):
    config = ScheduleConfig(task_type="auto_processing", cron_expression="0 18 * * *", enabled=False)
    db_session.add(config)
    await db_session.commit()
    await db_session.refresh(config)

    response = await client.put(
        f"/api/admin/schedules/{config.id}",
        json={"cron_expression": "invalid"},
        cookies=auth_cookies,
    )
    assert response.status_code == 422
