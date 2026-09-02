import os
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
    
    JWT_SECRET_KEY: str = "super_secret_dev_key_2026_change_in_prod"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    TAVILY_API_KEY: str = ""
    NUTRIENT_API_KEY: str = ""

settings = Settings()
