import httpx
import structlog

from app.common.exceptions import ExternalServiceError
from app.config import settings

logger = structlog.get_logger(__name__)

RETRY_DELAYS = [1, 2, 4]


async def _request_with_retry(method: str, path: str, json_data: dict | None = None) -> dict:
    url = f"{settings.CRAWLER_URL}{path}"
    last_error = None

    for attempt, delay in enumerate([0] + RETRY_DELAYS):
        if attempt > 0:
            import asyncio
            await asyncio.sleep(delay)

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                if method == "GET":
                    resp = await client.get(url)
                else:
                    resp = await client.post(url, json=json_data)

                if resp.status_code >= 500:
                    last_error = Exception(f"Crawler HTTP {resp.status_code}")
                    await logger.awarning("crawler_retry", path=path, status=resp.status_code, attempt=attempt + 1)
                    continue

                if resp.status_code >= 400:
                    return resp.json()

                return resp.json()

        except (httpx.ConnectError, httpx.TimeoutException) as e:
            last_error = e
            await logger.awarning("crawler_retry", path=path, error=str(e), attempt=attempt + 1)
            continue

    raise ExternalServiceError(f"Crawler unavailable after retries: {last_error}", code="EXT_001")


async def crawl_url(url: str) -> dict:
    return await _request_with_retry("POST", "/crawl/url", {"url": url})


async def crawl_trends(source: str) -> dict:
    return await _request_with_retry("POST", "/crawl/trends", {"source": source})


async def crawl_sns(platform: str, account_url: str, max_posts: int = 10) -> dict:
    return await _request_with_retry("POST", "/crawl/sns", {"platform": platform, "account_url": account_url, "max_posts": max_posts})


async def health_check() -> bool:
    try:
        result = await _request_with_retry("GET", "/health")
        return result.get("status") == "healthy"
    except Exception:
        return False
