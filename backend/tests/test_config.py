"""Tests for environment configuration validation."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_mock_mode_allows_missing_sarvam_api_key() -> None:
    settings = Settings(sakhie_mock_mode=True, sarvam_api_key="")
    assert settings.sakhie_mock_mode is True
    assert settings.sarvam_api_key == ""


def test_live_mode_requires_sarvam_api_key() -> None:
    with pytest.raises(ValidationError, match="SARVAM_API_KEY is required"):
        Settings(sakhie_mock_mode=False, sarvam_api_key="")


def test_live_mode_accepts_non_empty_sarvam_api_key() -> None:
    settings = Settings(sakhie_mock_mode=False, sarvam_api_key="test-key-value")
    assert settings.sakhie_mock_mode is False
    assert settings.sarvam_api_key == "test-key-value"


def test_invalid_sarvam_base_url_rejected() -> None:
    with pytest.raises(ValidationError, match="SARVAM_BASE_URL"):
        Settings(sarvam_base_url="ftp://api.sarvam.ai")


def test_cors_origin_list_parsing() -> None:
    settings = Settings(cors_origins="http://localhost:3000, http://localhost:5173 ")
    assert settings.cors_origin_list == [
        "http://localhost:3000",
        "http://localhost:5173",
    ]
