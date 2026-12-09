"""Application configuration for the MediCore AI/ML & OCR microservice."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or defaults."""

    APP_NAME: str = "MediCore AI/ML & OCR Microservice"
    APP_VERSION: str = "1.0.0"
    AI_SERVICE_SHARED_SECRET: str = "medicore-internal-service-token-dev"
    REQUIRE_SHARED_SECRET: bool = False
    MODEL_DIR: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parent / "models"
    )
    TESSERACT_CMD: str | None = None
    RANDOM_SEED: int = 42
    CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    settings = Settings()
    settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    return settings
