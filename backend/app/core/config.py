"""Application configuration and environment validation."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="Sakhie Backend")
    app_env: Literal["development", "test", "production"] = Field(default="development")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO")

    sakhie_mock_mode: bool = Field(default=True)
    database_url: str = Field(default="sqlite:///./sakhie.db")
    cors_origins: str = Field(default="http://localhost:3000,http://localhost:5173")

    sarvam_api_key: str = Field(default="")
    sarvam_base_url: str = Field(default="https://api.sarvam.ai")
    sarvam_stt_model: str = Field(default="saaras:v4")
    sarvam_tts_model: str = Field(default="bulbul:v4-flash")
    sarvam_timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("DATABASE_URL must not be empty.")
        return cleaned

    @field_validator("sarvam_base_url")
    @classmethod
    def validate_sarvam_base_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("SARVAM_BASE_URL must start with http:// or https://.")
        return cleaned

    @model_validator(mode="after")
    def validate_sarvam_credentials_for_live_mode(self) -> "Settings":
        if not self.sakhie_mock_mode and not self.sarvam_api_key.strip():
            raise ValueError(
                "SARVAM_API_KEY is required when SAKHIE_MOCK_MODE=false."
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
