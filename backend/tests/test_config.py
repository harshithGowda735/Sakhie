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


def test_verified_bulbul_v3_tts_defaults_and_overrides() -> None:
    defaults = Settings(sakhie_mock_mode=True)
    assert defaults.sarvam_tts_model == "bulbul:v3"
    assert defaults.sarvam_tts_speaker_kn == "rupali"
    assert defaults.sarvam_tts_sample_rate == 24000
    assert defaults.speaker_for_language("kn-IN") == "rupali"
    assert defaults.speaker_for_language("hi-IN") == defaults.sarvam_tts_speaker_hi
    assert defaults.speaker_for_language("en-IN") == defaults.sarvam_tts_speaker_en

    overridden = Settings(
        sakhie_mock_mode=True,
        sarvam_tts_model="bulbul:v4-flash",
        sarvam_tts_speaker_kn="custom_kn_voice",
        sarvam_tts_speaker_hi="custom_hi_voice",
        sarvam_tts_speaker_en="custom_en_voice",
        sarvam_tts_sample_rate=16000,
    )
    assert overridden.sarvam_tts_model == "bulbul:v4-flash"
    assert overridden.sarvam_tts_sample_rate == 16000
    assert overridden.speaker_for_language("kn-IN") == "custom_kn_voice"
    assert overridden.speaker_for_language("hi-IN") == "custom_hi_voice"
    assert overridden.speaker_for_language("en-IN") == "custom_en_voice"
