from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str
    POSTGRES_DB: str = "blog_automation"
    POSTGRES_USER: str = "blogadmin"
    POSTGRES_PASSWORD: str = ""

    # Auth
    SECRET_KEY: str
    JWT_EXPIRY_HOURS: int = 24
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin"

    # LLM
    GEMINI_API_KEY: str = ""

    # Services
    CRAWLER_URL: str = "http://crawler:8001"
    CORS_ORIGINS: str = "http://localhost:3000"

    # Security
    LOGIN_MAX_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15

    # Logging
    LOG_LEVEL: str = "INFO"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
