"""Unit tests for Sarvam STT, Chat, TTS providers and shared HTTP client."""

import asyncio
import base64
import json

import httpx
import pytest

from app.core.config import Settings
from app.core.exceptions import AppError
from app.providers.sarvam_chat import SarvamChatProvider
from app.providers.sarvam_http import SarvamHttpClient
from app.providers.sarvam_stt import SarvamSTTProvider
from app.providers.sarvam_tts import SarvamTTSProvider

SAMPLE_WAV_B64 = base64.b64encode(b"RIFF\x24\x00\x00\x00WAVEfmt ").decode("ascii")


def _settings(**overrides) -> Settings:
    defaults = {
        "sakhie_mock_mode": False,
        "sarvam_api_key": "test-secret-key",
        "sarvam_base_url": "https://api.sarvam.ai",
        "sarvam_stt_model": "saaras:v4",
        "sarvam_chat_model": "sarvam-105b-conversations",
        "sarvam_tts_model": "bulbul:v3",
        "sarvam_max_retries": 2,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _make_client(handler, settings: Settings | None = None) -> SarvamHttpClient:
    cfg = settings or _settings()
    transport = httpx.MockTransport(handler)
    async_client = httpx.AsyncClient(base_url=cfg.sarvam_base_url, transport=transport)
    return SarvamHttpClient(settings=cfg, client=async_client, backoff_base_seconds=0.0)


@pytest.mark.parametrize(
    ("lang_hint", "returned_lang", "transcript", "prob"),
    [
        ("hi-IN", "hi-IN", "नमस्ते सखी", None),
        ("kn-IN", "kn-IN", "ನನಗೆ ಒಂದು ಭಜನೆ ಹಾಕು", None),
        ("en-IN", "en-IN", "Hello Sakhie", None),
        ("unknown", "kn-IN", "ನಮಸ್ಕಾರ", 0.94),
    ],
)
def test_stt_request_and_response_parsing(
    lang_hint: str,
    returned_lang: str,
    transcript: str,
    prob: float | None,
) -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["api_key"] = request.headers.get("api-subscription-key")
        captured["content_type"] = request.headers.get("content-type", "")
        captured["body"] = request.content.decode("utf-8", errors="ignore")
        payload = {
            "request_id": "stt-req-123",
            "transcript": transcript,
            "language_code": returned_lang,
        }
        if prob is not None:
            payload["language_probability"] = prob
        return httpx.Response(200, json=payload)

    settings = _settings()
    http_client = _make_client(handler, settings)
    provider = SarvamSTTProvider(http_client=http_client, settings=settings)

    result = asyncio.run(
        provider.transcribe(
            audio_bytes=b"fake-wav-bytes",
            filename="sample.wav",
            content_type="audio/wav",
            language_code=lang_hint,
        )
    )

    assert captured["method"] == "POST"
    assert captured["path"] == "/speech-to-text"
    assert captured["api_key"] == "test-secret-key"
    assert "multipart/form-data" in captured["content_type"]
    assert "saaras:v4" in captured["body"]
    assert lang_hint in captured["body"]
    assert result.transcript == transcript
    assert result.language_code == returned_lang
    assert result.language_probability == prob
    assert result.request_id == "stt-req-123"
    assert result.model == "saaras:v4"


def test_stt_rejects_empty_transcript() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"request_id": "r1", "transcript": "   ", "language_code": "hi-IN"},
        )

    settings = _settings()
    provider = SarvamSTTProvider(_make_client(handler, settings), settings)
    with pytest.raises(AppError) as exc_info:
        asyncio.run(provider.transcribe(b"data", "a.wav", "audio/wav", "hi-IN"))
    assert exc_info.value.code == "empty_transcription"
    assert exc_info.value.status_code == 422


def test_chat_request_construction_and_response_parsing() -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["api_key"] = request.headers.get("api-subscription-key")
        captured["affinity"] = request.headers.get("x-session-affinity")
        captured["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "id": "chat-req-456",
                "model": "sarvam-105b-conversations",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": "ನಮಸ್ಕಾರ, ನಾನು ಸಖಿ.",
                        },
                        "finish_reason": "stop",
                    }
                ],
            },
        )

    settings = _settings()
    provider = SarvamChatProvider(_make_client(handler, settings), settings)
    result = asyncio.run(
        provider.generate_reply(
            transcript="ನಮಸ್ಕಾರ",
            language_code="kn-IN",
            history=[{"role": "user", "content": "hi"}],
            session_id="sess-1",
        )
    )

    assert captured["path"] == "/v2/chat/completions"
    assert captured["api_key"] == "test-secret-key"
    assert captured["affinity"] == "sess-1"
    payload = captured["payload"]
    assert payload["model"] == "sarvam-105b-conversations"
    assert payload["messages"][0]["role"] == "system"
    assert "Sakhie" in payload["messages"][0]["content"]
    assert "Kannada" in payload["messages"][0]["content"]
    assert payload["messages"][-1] == {"role": "user", "content": "ನಮಸ್ಕಾರ"}
    assert result.reply_text == "ನಮಸ್ಕಾರ, ನಾನು ಸಖಿ."
    assert result.request_id == "chat-req-456"


def test_tts_request_construction_and_base64_parsing() -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["api_key"] = request.headers.get("api-subscription-key")
        captured["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={"request_id": "tts-req-789", "audios": [SAMPLE_WAV_B64]},
        )

    settings = _settings()
    provider = SarvamTTSProvider(_make_client(handler, settings), settings)
    result = asyncio.run(provider.synthesize(text="ನಮಸ್ಕಾರ", language_code="kn-IN"))

    assert captured["path"] == "/text-to-speech"
    assert captured["api_key"] == "test-secret-key"
    payload = captured["payload"]
    assert payload["model"] == "bulbul:v3"
    assert payload["language_code"] == "kn-IN"
    assert payload["speaker"] == "rupali"
    assert payload["speech_sample_rate"] == 24000
    assert payload["text"] == "ನಮಸ್ಕಾರ"
    assert result.audio_base64 == SAMPLE_WAV_B64
    assert result.request_id == "tts-req-789"
    assert result.model == "bulbul:v3"
    assert result.speaker == "rupali"
    assert result.sample_rate == 24000


def test_tts_rejects_text_over_2500_chars() -> None:
    called = False

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, json={"audios": [SAMPLE_WAV_B64]})

    settings = _settings()
    provider = SarvamTTSProvider(_make_client(handler, settings), settings)
    with pytest.raises(AppError) as exc_info:
        asyncio.run(provider.synthesize(text="a" * 2501, language_code="en-IN"))
    assert exc_info.value.code == "tts_text_too_long"
    assert called is False


def test_http_auth_error_not_retried() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(401, json={"error": "unauthorized"})

    client = _make_client(handler)
    with pytest.raises(AppError) as exc_info:
        asyncio.run(client.post_json("/v2/chat/completions", {}, stage="chat"))
    assert exc_info.value.code == "sarvam_auth_error"
    assert exc_info.value.status_code == 502
    assert attempts == 1


def test_http_rate_limit_retried_and_mapped() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(429, json={"error": "too_many_requests"})

    client = _make_client(handler, _settings(sarvam_max_retries=2))
    with pytest.raises(AppError) as exc_info:
        asyncio.run(client.post_json("/v2/chat/completions", {}, stage="chat"))
    assert exc_info.value.code == "sarvam_rate_limited"
    assert exc_info.value.status_code == 429
    assert attempts == 3


def test_http_timeout_retried_and_mapped() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("timed out")

    client = _make_client(handler, _settings(sarvam_max_retries=1))
    with pytest.raises(AppError) as exc_info:
        asyncio.run(client.post_json("/text-to-speech", {}, stage="tts"))
    assert exc_info.value.code == "sarvam_timeout"
    assert exc_info.value.status_code == 504
    assert attempts == 2


def test_http_transient_503_recovers_on_retry() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503, json={"error": "unavailable"})
        return httpx.Response(200, json={"ok": True})

    client = _make_client(handler, _settings(sarvam_max_retries=2))
    body = asyncio.run(client.post_json("/v2/chat/completions", {}, stage="chat"))
    assert body == {"ok": True}
    assert attempts == 2


def test_missing_api_key_raises_error_at_request_time() -> None:
    settings = Settings(sakhie_mock_mode=True, sarvam_api_key="")
    client = _make_client(lambda _r: httpx.Response(200, json={}), settings=settings)
    with pytest.raises(AppError) as exc_info:
        asyncio.run(client.post_json("/v2/chat/completions", {}, stage="chat"))
    assert exc_info.value.code == "sarvam_missing_api_key"
    assert exc_info.value.status_code == 503
