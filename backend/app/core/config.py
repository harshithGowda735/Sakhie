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
    sarvam_stt_mode: Literal[
        "transcribe", "translate", "verbatim", "translit", "codemix"
    ] = Field(default="transcribe")
    sarvam_chat_model: str = Field(default="sarvam-105b-conversations")
    sarvam_tts_model: str = Field(default="bulbul:v3")
    sarvam_tts_speaker_hi: str = Field(default="ritu")
    sarvam_tts_speaker_kn: str = Field(default="rupali")
    sarvam_tts_speaker_en: str = Field(default="priya")
    sarvam_tts_sample_rate: int = Field(default=24000)
    sarvam_connect_timeout_seconds: float = Field(default=5.0, gt=0.0, le=60.0)
    sarvam_timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    sarvam_max_retries: int = Field(default=2, ge=0, le=5)

    # Provider routing (overrides BUILD_PLAN.md OpenAI fallback; speech stays on Sarvam)
    main_brain: Literal["sarvam", "groq"] = Field(default="sarvam")
    fallback: Literal["sarvam", "groq", "none"] = Field(default="groq")
    screen_agent: Literal["sarvam", "groq"] = Field(default="sarvam")
    use_openai: bool = Field(default=False)

    # Groq (OpenAI-compatible text reasoning only)
    groq_api_key: str = Field(default="")
    groq_base_url: str = Field(default="https://api.groq.com/openai/v1")
    groq_model: str = Field(default="")
    groq_connect_timeout_seconds: float = Field(default=5.0, gt=0.0, le=60.0)
    groq_timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    groq_max_retries: int = Field(default=1, ge=0, le=5)

    sarvam_max_audio_duration_seconds: float = Field(default=30.0, gt=0.0, le=30.0)
    sarvam_max_audio_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    sarvam_max_tts_chars: int = Field(default=2500, gt=0, le=2500)

    conversation_history_window: int = Field(default=8, ge=1, le=50)
    conversation_context_max_chars: int = Field(default=4000, ge=500, le=32000)
    memory_retrieval_limit: int = Field(default=5, ge=1, le=20)
    memory_auto_extract_enabled: bool = Field(default=True)
    memory_min_confidence: float = Field(default=0.75, ge=0.0, le=1.0)

    voice_message_storage_dir: str = Field(default="./data/family_audio")
    voice_message_max_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    voice_message_max_duration_seconds: float = Field(default=120.0, gt=0.0, le=300.0)

    # Stage 7: Authentication, QR pairing & consent configuration
    auth_jwt_secret: str = Field(default="dev-only-change-me-in-production-32b")
    auth_access_token_ttl_minutes: int = Field(default=30, ge=5, le=1440)
    auth_refresh_token_ttl_days: int = Field(default=14, ge=1, le=90)
    auth_rate_limit_max_attempts: int = Field(default=20, ge=3, le=500)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=10, le=3600)
    allow_dev_user_header: bool = Field(default=True)
    invitation_expiry_minutes: int = Field(default=15, ge=1, le=1440)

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

    @field_validator("groq_base_url")
    @classmethod
    def validate_groq_base_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("GROQ_BASE_URL must start with http:// or https://.")
        return cleaned

    @field_validator("sarvam_tts_sample_rate")
    @classmethod
    def validate_sample_rate(cls, value: int) -> int:
        allowed = {8000, 16000, 22050, 24000, 32000, 44100, 48000}
        if value not in allowed:
            raise ValueError(f"SARVAM_TTS_SAMPLE_RATE must be one of {sorted(allowed)}.")
        return value

    @model_validator(mode="after")
    def validate_sarvam_credentials_for_live_mode(self) -> "Settings":
        if not self.sakhie_mock_mode and not self.sarvam_api_key.strip():
            raise ValueError(
                "SARVAM_API_KEY is required when SAKHIE_MOCK_MODE=false."
            )
        if self.app_env == "production":
            if self.auth_jwt_secret == "dev-only-change-me-in-production-32b" or len(self.auth_jwt_secret) < 32:
                raise ValueError(
                    "AUTH_JWT_SECRET must be set to a strong (>=32 char) secret in production."
                )
        return self

    @property
    def dev_user_header_enabled(self) -> bool:
        """Strictly disabled in production regardless of env flag."""
        return self.app_env != "production" and self.allow_dev_user_header

    def speaker_for_language(self, language_code: str) -> str:
        """Return the configured Sarvam TTS speaker ID for the requested language."""
        mapping = {
            "hi-IN": self.sarvam_tts_speaker_hi,
            "kn-IN": self.sarvam_tts_speaker_kn,
            "en-IN": self.sarvam_tts_speaker_en,
        }
        return mapping.get(language_code, self.sarvam_tts_speaker_en)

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
