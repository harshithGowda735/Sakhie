"""Tests for Mock Mode voice pipeline and live-mode 501 guard."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import build_engine, build_session_factory, get_db, init_db
from app.main import create_app


@pytest.mark.parametrize(
    ("language_code", "transcript", "expected_fragment"),
    [
        ("hi-IN", "Rahul ko phone lagao", "Namaste, main Sakhie hoon."),
        ("kn-IN", "ನನಗೆ ಒಂದು ಭಜನೆ ಹಾಕು", "Namaskara, naanu Sakhie."),
        ("en-IN", "Remind me about medicine", "Hello, I am Sakhie."),
    ],
)
def test_mock_voice_turn_returns_predictable_mock_response(
    client: TestClient,
    language_code: str,
    transcript: str,
    expected_fragment: str,
) -> None:
    response = client.post(
        "/api/v1/voice/turn",
        json={"transcript": transcript, "language_code": language_code},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["is_mock"] is True
    assert data["provider"] == "mock"
    assert "Mock mode active" in data["notice"]
    assert data["language_code"] == language_code
    assert expected_fragment in data["reply_text"]
    assert transcript in data["reply_text"]
    assert data["session_id"]


def test_live_mode_returns_501_until_sarvam_integrated(tmp_path: Path) -> None:
    db_file = tmp_path / "test_live_guard.db"
    db_url = f"sqlite:///{db_file}"
    live_settings = Settings(
        app_env="test",
        sakhie_mock_mode=False,
        sarvam_api_key="dummy-key-for-config-only",
        database_url=db_url,
    )
    test_engine = build_engine(db_url)
    init_db(test_engine)
    session_factory = build_session_factory(test_engine)

    app = create_app(custom_settings=live_settings)
    app.dependency_overrides[get_settings] = lambda: live_settings

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as live_client:
        response = live_client.post(
            "/api/v1/voice/turn",
            json={"transcript": "Hello", "language_code": "en-IN"},
        )

    test_engine.dispose()
    assert response.status_code == status.HTTP_501_NOT_IMPLEMENTED
    data = response.json()
    assert data["error"] == "sarvam_not_implemented"
