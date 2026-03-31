from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from app.routers.crawl import router as crawl_router
from app.services.browser import browser_manager

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await browser_manager.start()
    yield
    await browser_manager.stop()


app = FastAPI(title="Blog Automation Crawler", version="0.1.0", lifespan=lifespan)

app.include_router(crawl_router)


@app.get("/health")
async def health_check():
    if browser_manager.is_connected:
        return {"status": "healthy", "browser": "connected"}

    try:
        await browser_manager.ensure_browser()
        return {"status": "healthy", "browser": "reconnected"}
    except Exception:
        return {"status": "unhealthy", "browser": "disconnected"}
