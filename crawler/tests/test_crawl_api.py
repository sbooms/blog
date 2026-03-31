import pytest
from httpx import AsyncClient


async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "unhealthy")


async def test_crawl_url_invalid(client: AsyncClient):
    response = await client.post("/crawl/url", json={"url": "file:///etc/passwd"})
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "CRW_001"


async def test_crawl_url_ssrf_localhost(client: AsyncClient):
    response = await client.post("/crawl/url", json={"url": "http://localhost:8000/api/health"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "CRW_001"


async def test_crawl_url_ssrf_private_ip(client: AsyncClient):
    response = await client.post("/crawl/url", json={"url": "http://192.168.1.1/"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "CRW_001"


async def test_crawl_url_ssrf_internal_host(client: AsyncClient):
    response = await client.post("/crawl/url", json={"url": "http://backend:8000/"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "CRW_001"


async def test_crawl_trends_invalid_source(client: AsyncClient):
    response = await client.post("/crawl/trends", json={"source": "invalid"})
    assert response.status_code == 422


async def test_crawl_sns_invalid_url(client: AsyncClient):
    response = await client.post("/crawl/sns", json={"platform": "twitter", "account_url": "http://127.0.0.1/"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "CRW_001"
