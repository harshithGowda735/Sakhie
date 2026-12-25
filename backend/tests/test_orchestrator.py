"""Tests for ConversationOrchestrator, context budgeting, and multi-turn voice flow."""

import asyncio
import base64
import io
import json
import wave
from collections.abc import Generator
from pathlib import Path

import httpx
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.routes.voice import get_sarvam_http_client
from app.core.config import Settings, get_settings
from app.db.models import ConversationEvent, User
from app.db.session import build_engine, build_session_factory, get_db, init_db
from app.main import create_app
from app.providers.sarvam_http import SarvamHttpClient
from app.services.conversation_context import build_conversation_context
from app.services.conversation_history import create_session, persist_conversation_turn
from app.services.conversation_orchestrator import ConversationOrchestrator
from app.services.memory_service import list_memories, set_memory_preference


def _wav_bytes() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * 4000)
    return buf.getvalue()


SAMPLE_WAV = _wav_bytes()
SAMPLE_B64 = base64.b64encode(SAMPLE_WAV).decode("ascii")


def test_context_budget_keeps_newest_messages(db_session: Session) -> None:
    db_session.add(User(id="ctx-user", name="ctx-user", role="elderly", preferred_language="en-IN"))
    db_session.commit()
    session = create_session(db_session, "ctx-user", "en-IN", is_mock=True)
    for i in range(6):
        persist_conversation_turn(
            db=db_session,
            session=session,
            language_code="en-IN",
            user_text=f"old message {i} " + ("x" * 100),
            assistant_text=f"reply {i} " + ("y" * 100),
            is_mock=False,
        )

    from app.services.conversation_history import get_recent_messages

    recent = get_recent_messages(db_session, session.id, window=20)
    bundle = build_conversation_context(
        session=session,
        recent_events=recent,
        memories=[],
        current_transcript="latest",
        max_chars=500,
    )
    assert bundle.dropped_message_count > 0
    assert bundle.included_message_count > 0
    assert "reply 5" in bundle.messages[-1]["content"]


def test_orchestrator_extracts_then_retrieves_memory_across_turns(
    tmp_path: Path,
) -> None:
    chat_payloads: list[dict] = []
    stt_turns = [
        ("My daughter's name is Ananya.", "en-IN"),
        ("Can you help me call my daughter?", "en-IN"),
    ]
    turn_idx = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal turn_idx
        if request.url.path == "/speech-to-text":
            text, lang = stt_turns[turn_idx]
            turn_idx += 1
            return httpx.Response(
                200,
                json={"request_id": f"stt-{turn_idx}", "transcript": text, "language_code": lang},
            )
        if request.url.path == "/v2/chat/completions":
            chat_payloads.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(
                200,
                json={
                    "id": "chat-x",
                    "model": "sarvam-105b-conversations",
                    "choices": [{"message": {"role": "assistant", "content": "I am Sakhie. Phone actions are not active yet."}}],
                },
            )
        if request.url.path == "/text-to-speech":
            return httpx.Response(200, json={"request_id": "tts-x", "audios": [SAMPLE_B64]})
        return httpx.Response(404)

    db_file = tmp_path / "orch_test.db"
    db_url = f"sqlite:///{db_file}"
    settings = Settings(
        app_env="test",
        sakhie_mock_mode=False,
        sarvam_api_key="test-key",
        database_url=db_url,
    )
    eng = build_engine(db_url)
    init_db(eng)
    sf = build_session_factory(eng)
    sarvam_http = SarvamHttpClient(
        settings=settings,
        client=httpx.AsyncClient(base_url=settings.sarvam_base_url, transport=httpx.MockTransport(handler)),
        backoff_base_seconds=0.0,
    )
    app = create_app(custom_settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_sarvam_http_client] = lambda: sarvam_http

    def override_db() -> Generator[Session, None, None]:
        db = sf()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    headers = {"X-User-Id": "elderly-1"}

    with TestClient(app) as c:
        r1 = c.post(
            "/api/v1/voice/audio-turn",
            files={"audio": ("t1.wav", SAMPLE_WAV, "audio/wav")},
            data={"language_code": "en-IN"},
            headers=headers,
        )
        assert r1.status_code == status.HTTP_200_OK
        sid = r1.json()["session_id"]

        r2 = c.post(
            "/api/v1/voice/audio-turn",
            files={"audio": ("t2.wav", SAMPLE_WAV, "audio/wav")},
            data={"language_code": "en-IN", "session_id": sid},
            headers=headers,
        )
        assert r2.status_code == status.HTTP_200_OK

    # Turn 2 chat payload includes retrieved memory framed as reference data only.
    turn2_system_msgs = [
        m["content"] for m in chat_payloads[1]["messages"] if m["role"] == "system"
    ]
    assert any("daughter name: Ananya" in msg for msg in turn2_system_msgs)
    assert any("reference data only" in msg for msg in turn2_system_msgs)

    with sf() as db:
        mems, total = list_memories(db, "elderly-1")
        assert total == 1
        assert mems[0].key == "daughter_name"
        assert mems[0].value == "Ananya"
    eng.dispose()


def test_disabled_memory_skips_extraction(db_session: Session) -> None:
    db_session.add(User(id="no-mem-user", name="no-mem-user", role="elderly", preferred_language="en-IN"))
    db_session.commit()
    set_memory_preference(db_session, "no-mem-user", memory_enabled=False)
    orch = ConversationOrchestrator(Settings(sakhie_mock_mode=True))
    res = asyncio.run(
        orch.process_turn(
            db=db_session,
            transcript="My daughter's name is Ananya.",
            language_code="en-IN",
            user_id="no-mem-user",
            session_id=None,
            is_mock=True,
            mock_reply_text="Okay.",
        )
    )
    assert res.extracted_memories_count == 0
    mems, total = list_memories(db_session, "no-mem-user")
    assert total == 0
    assert mems == []
