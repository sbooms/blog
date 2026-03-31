from datetime import datetime

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(BaseModel):
    username: str
    message: str = "Login successful"


class UserInfo(BaseModel):
    id: int
    username: str
    last_login: datetime | None

    model_config = {"from_attributes": True}


class LogoutResponse(BaseModel):
    message: str = "Logged out"


class HealthResponse(BaseModel):
    status: str
    db: str
