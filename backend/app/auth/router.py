from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.auth.schemas import HealthResponse, LoginRequest, LoginResponse, LogoutResponse, UserInfo
from app.auth.service import authenticate_user, create_access_token
from app.config import settings
from app.database import get_db
from app.models.models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    ip_address = request.client.host if request.client else "unknown"
    user = await authenticate_user(db, body.username, body.password, ip_address)

    token = create_access_token(user.id, user.username)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        path="/api",
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
    )
    return LoginResponse(username=user.username)


@router.post("/logout", response_model=LogoutResponse)
async def logout(response: Response):
    response.delete_cookie(key="access_token", path="/api")
    return LogoutResponse()


@router.get("/me", response_model=UserInfo)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


health_router = APIRouter(tags=["health"])


@health_router.get("/api/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return HealthResponse(status="healthy", db="connected")
    except Exception:
        return HealthResponse(status="unhealthy", db="disconnected")
