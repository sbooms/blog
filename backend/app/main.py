from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.admin.router import router as admin_router
from app.auth.router import health_router, router as auth_router
from app.collection.router import router as collection_router
from app.common.error_handlers import register_error_handlers
from app.common.middleware import CorrelationIdMiddleware, SecurityHeadersMiddleware
from app.config import settings
from app.logging_config import setup_logging
from app.output.router import router as output_router
from app.processing.router import router as processing_router

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.scheduler.service import init_scheduler, shutdown_scheduler
    await init_scheduler()
    yield
    await shutdown_scheduler()


app = FastAPI(
    title="Blog Automation API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
    max_age=600,
)

register_error_handlers(app)

app.include_router(auth_router)
app.include_router(collection_router)
app.include_router(processing_router)
app.include_router(output_router)
app.include_router(admin_router)
app.include_router(health_router)
