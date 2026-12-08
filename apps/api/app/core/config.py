import os
import secrets
from urllib.parse import urlsplit
from cryptography.fernet import Fernet
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Path to .env file (project root: apps/api/app/core/ → project root)
ENV_FILE = Path(__file__).resolve().parents[4] / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ENV_FILE), env_file_encoding="utf-8", extra="ignore")
    
    PROJECT_NAME: str = "Indian Credit Card Intelligence Platform API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./credit_card_local.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    JWT_SECRET_KEY: str = ""
    RAG_ENCRYPTION_KEY: str = ""
    PUBLIC_ORIGIN: str = ""
    DAILY_EXPENSIVE_REQUEST_LIMIT: int = 200
    POLICY_RETENTION_HOURS: int = 24
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    TAVILY_API_KEY: str = ""
    NUTRIENT_API_KEY: str = ""

settings = Settings()
if not settings.JWT_SECRET_KEY:
    if settings.ENVIRONMENT == "production":
        raise RuntimeError("Set a strong JWT_SECRET_KEY in production.")
    settings.JWT_SECRET_KEY = secrets.token_urlsafe(48)
if len(settings.JWT_SECRET_KEY) < 32:
    raise RuntimeError("JWT_SECRET_KEY must be at least 32 characters.")

if settings.ENVIRONMENT == "production":
    origin = urlsplit(settings.PUBLIC_ORIGIN)
    if origin.scheme != "https" or not origin.netloc or origin.path or origin.query or origin.fragment:
        raise RuntimeError("PUBLIC_ORIGIN must be the exact HTTPS origin without a trailing slash.")
    if not settings.RAG_ENCRYPTION_KEY:
        raise RuntimeError("Set a separate stable RAG_ENCRYPTION_KEY in production.")
if settings.RAG_ENCRYPTION_KEY:
    Fernet(settings.RAG_ENCRYPTION_KEY.encode("ascii"))
if settings.DAILY_EXPENSIVE_REQUEST_LIMIT < 1 or not 1 <= settings.POLICY_RETENTION_HOURS <= 168:
    raise RuntimeError("Invalid request quota or retention setting.")

if settings.JWT_ALGORITHM != "HS256":
    raise RuntimeError("Only HS256 is supported.")
