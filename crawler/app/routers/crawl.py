from datetime import UTC, datetime

import structlog
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas import (
    CrawlURLRequest,
    CrawlURLResponse,
    SNSRequest,
    SNSResponse,
    TrendItem,
    TrendRequest,
    TrendResponse,
)
from app.services.browser import browser_manager, is_ssrf_url

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/crawl", tags=["crawl"])


def _error_response(code: str, message: str, url: str | None = None, status_code: int = 500) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "url": url}},
    )


@router.post("/url", response_model=CrawlURLResponse)
async def crawl_url(body: CrawlURLRequest):
    if is_ssrf_url(body.url):
        return _error_response("CRW_001", "Invalid or blocked URL", body.url, 422)

    try:
        content = await browser_manager.crawl_url(body.url)
        await logger.ainfo("crawl_url_success", url=body.url, content_length=len(content))
        return CrawlURLResponse(content=content, url=body.url, content_length=len(content))
    except Exception as e:
        error_msg = str(e)
        if "timeout" in error_msg.lower():
            return _error_response("CRW_002", f"Navigation timeout: {error_msg}", body.url, 504)
        if "HTTP" in error_msg:
            return _error_response("CRW_003", error_msg, body.url, 502)
        await logger.aerror("crawl_url_failed", url=body.url, error=error_msg)
        return _error_response("CRW_005", f"Browser error: {error_msg}", body.url, 500)


@router.post("/trends", response_model=TrendResponse)
async def crawl_trends(body: TrendRequest):
    try:
        if body.source == "google":
            items = await browser_manager.crawl_google_trends()
        else:
            items = await browser_manager.crawl_naver_trends()

        trend_items = [TrendItem(**item) for item in items]
        await logger.ainfo("crawl_trends_success", source=body.source, count=len(trend_items))
        return TrendResponse(source=body.source, items=trend_items, crawled_at=datetime.now(UTC))
    except Exception as e:
        await logger.aerror("crawl_trends_failed", source=body.source, error=str(e))
        return _error_response("CRW_004", f"Trend extraction failed: {e}", status_code=502)


@router.post("/sns", response_model=SNSResponse)
async def crawl_sns(body: SNSRequest):
    if is_ssrf_url(body.account_url):
        return _error_response("CRW_001", "Invalid or blocked URL", body.account_url, 422)

    try:
        posts_data = await browser_manager.crawl_twitter(body.account_url, body.max_posts)
        from app.schemas import SNSPost

        posts = [SNSPost(**p) for p in posts_data]
        await logger.ainfo("crawl_sns_success", platform=body.platform, account=body.account_url, count=len(posts))
        return SNSResponse(
            platform=body.platform,
            account=body.account_url,
            posts=posts,
            crawled_at=datetime.now(UTC),
        )
    except Exception as e:
        error_msg = str(e)
        if "403" in error_msg or "login" in error_msg.lower():
            return _error_response("CRW_006", f"Access denied: {error_msg}", body.account_url, 403)
        await logger.aerror("crawl_sns_failed", account=body.account_url, error=error_msg)
        return _error_response("CRW_005", f"Browser error: {error_msg}", body.account_url, 500)
