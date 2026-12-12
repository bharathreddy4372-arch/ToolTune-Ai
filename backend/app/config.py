"""
FastAPI application configuration settings for ToolTune.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    PROJECT_NAME: str = "ToolTune API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database: SQLite async by default for zero-setup local dev; supports PostgreSQL via DATABASE_URL
    DATABASE_URL: str = "sqlite+aiosqlite:///./tooltune.db"

    # Model providers default keys
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
