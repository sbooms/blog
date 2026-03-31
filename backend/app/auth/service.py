from datetime import UTC, datetime, timedelta

import structlog
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exceptions import AuthenticationError, RateLimitError
from app.config import settings
from app.models.models import LoginAttempt, User

logger = structlog.get_logger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

JWT_ALGORITHM = "HS256"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(user_id: int, username: str) -> str:
    expire = datetime.now(UTC) + timedelta(hours=settings.JWT_EXPIRY_HOURS)
    payload = {"sub": str(user_id), "username": username, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except JWTError:
        raise AuthenticationError("Invalid or expired token")


async def check_lockout(db: AsyncSession, ip_address: str) -> tuple[bool, int | None]:
    window_start = datetime.now(UTC) - timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
    result = await db.execute(
        select(func.count(LoginAttempt.id)).where(
            LoginAttempt.ip_address == ip_address,
            LoginAttempt.success == False,  # noqa: E712
            LoginAttempt.attempted_at > window_start,
        )
    )
    fail_count = result.scalar_one()

    if fail_count >= settings.LOGIN_MAX_ATTEMPTS:
        latest = await db.execute(
            select(LoginAttempt.attempted_at)
            .where(
                LoginAttempt.ip_address == ip_address,
                LoginAttempt.success == False,  # noqa: E712
            )
            .order_by(LoginAttempt.attempted_at.desc())
            .limit(1)
        )
        last_attempt = latest.scalar_one_or_none()
        if last_attempt:
            lockout_expires = last_attempt + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
            now = datetime.now(UTC)
            if now < lockout_expires:
                remaining = int((lockout_expires - now).total_seconds())
                return True, remaining

    return False, None


async def record_login_attempt(db: AsyncSession, ip_address: str, username: str, success: bool) -> None:
    attempt = LoginAttempt(ip_address=ip_address, username=username, success=success)
    db.add(attempt)
    await db.flush()


async def authenticate_user(db: AsyncSession, username: str, password: str, ip_address: str) -> User:
    is_locked, remaining = await check_lockout(db, ip_address)
    if is_locked:
        await logger.awarning("login_lockout", ip_address=ip_address, remaining_seconds=remaining)
        raise RateLimitError(f"Too many login attempts. Try again in {remaining} seconds.")

    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        await record_login_attempt(db, ip_address, username, success=False)
        await logger.awarning("login_failure", username=username, ip_address=ip_address)
        raise AuthenticationError("Invalid credentials")

    await record_login_attempt(db, ip_address, username, success=True)
    user.last_login = datetime.now(UTC)
    await db.flush()

    await logger.ainfo("login_success", username=username, ip_address=ip_address)
    return user
