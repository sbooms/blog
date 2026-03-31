import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import hash_password
from app.models.models import User


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(username="admin", password_hash=hash_password("admin123"))
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def test_health_check(client: AsyncClient):
    response = await client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


async def test_login_success(client: AsyncClient, admin_user: User):
    response = await client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "admin"
    assert "access_token" in response.cookies


async def test_login_invalid_credentials(client: AsyncClient, admin_user: User):
    response = await client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert response.status_code == 401
    data = response.json()
    assert data["error"]["code"] == "AUTH_001"


async def test_login_nonexistent_user(client: AsyncClient):
    response = await client.post("/api/auth/login", json={"username": "nonexistent", "password": "test"})
    assert response.status_code == 401


async def test_get_me_unauthenticated(client: AsyncClient):
    response = await client.get("/api/auth/me")
    assert response.status_code == 401


async def test_get_me_authenticated(client: AsyncClient, admin_user: User):
    login_resp = await client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    cookies = login_resp.cookies
    response = await client.get("/api/auth/me", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "admin"


async def test_logout(client: AsyncClient, admin_user: User):
    login_resp = await client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    cookies = login_resp.cookies
    response = await client.post("/api/auth/logout", cookies=cookies)
    assert response.status_code == 200
    assert response.json()["message"] == "Logged out"
