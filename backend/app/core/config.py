from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict
from typing import Optional
import os
from pathlib import Path


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")

    APP_NAME: str = "DevFlow AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent

    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "https://*.devflow.ai"]
    CORS_CREDENTIALS: bool = True

    DATABASE_URL: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5432/devflow")
    DATABASE_SYNC_URL: str = Field(default="postgresql://postgres:postgres@localhost:5432/devflow")
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    SECRET_KEY: str = Field(default="change-me-in-production")
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ISSUER: str = "devflow-ai"
    JWT_AUDIENCE: str = "devflow-ai-users"

    OAUTH_GOOGLE_CLIENT_ID: Optional[str] = None
    OAUTH_GOOGLE_CLIENT_SECRET: Optional[str] = None
    OAUTH_MICROSOFT_CLIENT_ID: Optional[str] = None
    OAUTH_MICROSOFT_CLIENT_SECRET: Optional[str] = None
    OAUTH_MICROSOFT_TENANT: str = "common"

    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    OPENAI_DEFAULT_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_MAX_TOKENS: int = 4096
    OPENAI_TEMPERATURE: float = 0.7

    STORAGE_BACKEND: str = "local"
    STORAGE_LOCAL_PATH: str = "storage/uploads"
    STORAGE_S3_BUCKET: Optional[str] = None
    STORAGE_S3_REGION: Optional[str] = None
    STORAGE_S3_ACCESS_KEY: Optional[str] = None
    STORAGE_S3_SECRET_KEY: Optional[str] = None
    STORAGE_S3_ENDPOINT: Optional[str] = None
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: list[str] = Field(default=["pdf", "docx", "txt", "csv", "json", "png", "jpg", "jpeg"])

    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: Optional[str] = None
    SMTP_FROM_NAME: str = "DevFlow AI"
    SMTP_USE_TLS: bool = True

    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_AUTH: str = "10/minute"
    RATE_LIMIT_AI: str = "30/minute"

    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    SENTRY_DSN: Optional[str] = None
    OTEL_SERVICE_NAME: str = "devflow-ai"
    OTEL_EXPORTER_OTLP_ENDPOINT: Optional[str] = None

    MFA_ENABLED: bool = True
    EMAIL_VERIFICATION_REQUIRED: bool = True
    PASSWORD_MIN_LENGTH: int = 12
    MAX_LOGIN_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15
    SESSION_TIMEOUT_MINUTES: int = 60

    FEATURE_FLAGS: dict[str, bool] = Field(default={
        "ai_chat": True,
        "ai_summarization": True,
        "ai_content_generator": True,
        "ai_reports": True,
        "semantic_search": True,
        "workflow_automation": True,
        "api_access": True,
        "webhooks": True,
    })


settings = Settings()
