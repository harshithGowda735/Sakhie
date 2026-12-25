"""Integration tests for POST /api/v1/voice/audio-turn pipeline."""

import base64
import io
import json
import wave
from collections.abc import Generator
from pathlib import Path

import httpx
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.voice import get_sarvam_http_client
from app.core.config import Settings, get_settings
from app.db.models import ConversationEvent
from app.db.session import build_engine, build_session_factory, get_db, init_db
from app.main import create_app
from app.providers.sarvam_http import SarvamHttpClient


def _make_wav_bytes(duration_seconds: float = 1.0, sample_rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    nframes = int(sample_rate * duration_seconds)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * nframes)
    return buf.getvalue()


SAMPLE_TTS_B64 = base64.b64encode(_make_wav_bytes(0.2)).decode("ascii")


def _make_live_client(tmp_path: Path, handler) -> tuple[TestClient, object]:
    db_file = tmp_path / "pipeline_test.db"
    db_url = f"sqlite:///{db_file}"
    settings = Settings(
        app_env="test",
        sakhie_mock_mode=False,
        sarvam_api_key="live-test-key",
        database_url=db_url,
    )
    test_engine = build_engine(db_url)
    init_db(test_engine)
    session_factory = build_session_factory(test_engine)

    transport = httpx.MockTransport(handler)
    async_client = httpx.AsyncClient(
        base_url=settings.sarvam_base_url, transport=transport
    )
    sarvam_http = SarvamHttpClient(
        settings=settings, client=async_client, backoff_base_seconds=0.0
    )

    app = create_app(custom_settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_sarvam_http_client] = lambda: sarvam_http

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), (test_engine, session_factory)


def test_complete_live_audio_pipeline_and_context_persistence(tmp_path: Path) -> None:
    chat_calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "request_id": "stt-1",
                    "transcript": "ನನಗೆ ಒಂದು ಭಜನೆ ಹಾಕು",
                    "language_code": "kn-IN",
                    "language_probability": 0.96,
                },
            )
        if request.url.path == "/v2/chat/completions":
            chat_calls.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(
                200,
                json={
                    "id": "chat-1",
                    "model": "sarvam-105b-conversations",
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "ನಾನು ಸಖಿ. YouTube playback ಇನ್ನೂ ಸಕ್ರಿಯವಾಗಿಲ್ಲ.",
                            }
                        }
                    ],
                },
            )
        if request.url.path == "/text-to-speech":
            return httpx.Response(
                200,
                json={"request_id": "tts-1", "audios": [SAMPLE_TTS_B64]},
            )
        return httpx.Response(404)

    test_client, (test_engine, session_factory) = _make_live_client(tmp_path, handler)
    wav_bytes = _make_wav_bytes(1.0)

    with test_client:
        r1 = test_client.post(
            "/api/v1/voice/audio-turn",
            files={"audio": ("utterance.wav", wav_bytes, "audio/wav")},
            data={"language_code": "unknown"},
        )
        assert r1.status_code == status.HTTP_200_OK
        d1 = r1.json()
        assert d1["is_mock"] is False
        assert d1["transcript"] == "ನನಗೆ ಒಂದು ಭಜನೆ ಹಾಕು"
        assert d1["detected_language"] == "kn-IN"
        assert d1["language_probability"] == 0.96
        assert d1["audio_base64"] == SAMPLE_TTS_B64
        assert d1["audio_format"] == "wav"
        assert d1["providers"]["stt"]["model"] == "saaras:v4"
        assert d1["providers"]["chat"]["model"] == "sarvam-105b-conversations"
        assert d1["providers"]["tts"]["model"] == "bulbul:v3"
        assert d1["providers"]["tts"]["speaker"] == "rupali"
        assert d1["request_id"]
        session_id = d1["session_id"]

        # Second turn in the same session includes previous context in chat messages.
        r2 = test_client.post(
            "/api/v1/voice/audio-turn",
            files={"audio": ("followup.wav", wav_bytes, "audio/wav")},
            data={"language_code": "kn-IN", "session_id": session_id},
        )
        assert r2.status_code == status.HTTP_200_OK

    assert len(chat_calls) == 2
    assert len(chat_calls[1]["messages"]) > len(chat_calls[0]["messages"])

    with session_factory() as db:
        events = db.scalars(
            select(ConversationEvent).where(ConversationEvent.session_id == session_id)
        ).all()
        assert len(events) == 4

    test_engine.dispose()


def test_audio_turn_mock_mode_without_api_key(client: TestClient) -> None:
    wav_bytes = _make_wav_bytes(0.5)
    response = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("test.wav", wav_bytes, "audio/wav")},
        data={"language_code": "hi-IN"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["is_mock"] is True
    assert data["detected_language"] == "hi-IN"
    assert data["providers"]["stt"]["provider"] == "mock"
    assert "Mock mode active" in data["notice"]
    assert base64.b64decode(data["audio_base64"])


def test_audio_turn_rejects_empty_file(client: TestClient) -> None:
    response = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("empty.wav", b"", "audio/wav")},
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["error"] == "invalid_audio"


def test_audio_turn_rejects_unsupported_format(client: TestClient) -> None:
    response = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
    assert response.json()["error"] == "unsupported_audio_format"


def test_audio_turn_rejects_corrupted_wav(client: TestClient) -> None:
    response = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("bad.wav", b"not-a-real-wav", "audio/wav")},
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["error"] == "invalid_audio"


def test_audio_turn_rejects_wav_over_30_seconds(client: TestClient) -> None:
    long_wav = _make_wav_bytes(31.0, sample_rate=1000)
    response = client.post(
        "/api/v1/voice/audio-turn",
        files={"audio": ("long.wav", long_wav, "audio/wav")},
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert response.json()["error"] == "audio_too_long"
