"""Stage 4B tests: genuine son-to-mother voice messaging, storage, and orchestration."""

import asyncio
import io
import wave
from pathlib import Path

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.routes.family_messages import get_audio_storage
from app.core.config import Settings
from app.core.exceptions import AppError
from app.db.models import FamilyRelationship, User
from app.db.session import get_db
from app.services.audio_storage import LocalAudioStorage
from app.services.conversation_orchestrator import ConversationOrchestrator
from app.services.family_message_service import create_voice_message
from app.services.memory_service import upsert_memory


def _make_wav(duration_seconds: float = 0.5, sample_rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x01\x02" * int(sample_rate * duration_seconds))
    return buf.getvalue()


def _seed_family(db: Session) -> tuple[str, str, str, str]:
    mother = User(id="mother-4b", name="Lakshmi", role="elderly", preferred_language="kn-IN")
    son = User(id="son-4b", name="Arvind", role="caregiver", preferred_language="en-IN")
    stranger = User(id="stranger-4b", name="Stranger", role="elderly", preferred_language="en-IN")
    db.add_all([mother, son, stranger])
    db.flush()
    rel = FamilyRelationship(
        elderly_user_id=mother.id,
        caregiver_user_id=son.id,
        relationship_label="son",
        is_primary_contact=True,
    )
    db.add(rel)
    db.commit()
    return mother.id, son.id, stranger.id, rel.id


def _with_temp_storage(client: TestClient, tmp_path: Path) -> LocalAudioStorage:
    storage = LocalAudioStorage(root_dir=tmp_path / "audio_store")
    client.app.dependency_overrides[get_audio_storage] = lambda: storage
    return storage


def _get_test_db(client: TestClient) -> Session:
    gen = client.app.dependency_overrides[get_db]()
    return next(gen)


def test_upload_lifecycle_idempotency_and_ownership(
    client: TestClient, tmp_path: Path
) -> None:
    storage = _with_temp_storage(client, tmp_path)
    db = _get_test_db(client)
    mother_id, son_id, stranger_id, rel_id = _seed_family(db)
    db.close()

    wav = _make_wav(0.5)
    son_hdr = {"X-User-Id": son_id}
    mother_hdr = {"X-User-Id": mother_id}
    stranger_hdr = {"X-User-Id": stranger_id}

    # Stranger cannot upload through another family's relationship
    bad_sender = client.post(
        "/api/v1/family/messages",
        files={"audio": ("msg.wav", wav, "audio/wav")},
        data={"relationship_id": rel_id},
        headers=stranger_hdr,
    )
    assert bad_sender.status_code == status.HTTP_403_FORBIDDEN

    # Missing relationship -> 404
    missing_rel = client.post(
        "/api/v1/family/messages",
        files={"audio": ("msg.wav", wav, "audio/wav")},
        data={"relationship_id": "no-such-rel"},
        headers=son_hdr,
    )
    assert missing_rel.status_code == status.HTTP_404_NOT_FOUND

    # Valid upload by authorized son
    up = client.post(
        "/api/v1/family/messages",
        files={"audio": ("../../evil.wav", wav, "audio/wav")},
        data={"relationship_id": rel_id, "idempotency_key": "msg-idem-1"},
        headers=son_hdr,
    )
    assert up.status_code == status.HTTP_201_CREATED
    msg = up.json()
    msg_id = msg["id"]
    assert msg["status"] == "sent"
    assert "storage_key" not in msg
    assert "evil" not in msg["audio_endpoint"]

    # Duplicate idempotency key returns same message (HTTP 200)
    dup = client.post(
        "/api/v1/family/messages",
        files={"audio": ("msg.wav", wav, "audio/wav")},
        data={"relationship_id": rel_id, "idempotency_key": "msg-idem-1"},
        headers=son_hdr,
    )
    assert dup.status_code == status.HTTP_200_OK
    assert dup.json()["id"] == msg_id

    # Stranger cannot read metadata, stream audio, or mark played (404 avoids ID leakage)
    assert client.get(f"/api/v1/family/messages/{msg_id}", headers=stranger_hdr).status_code == 404
    assert client.get(f"/api/v1/family/messages/{msg_id}/audio", headers=stranger_hdr).status_code == 404
    assert client.post(f"/api/v1/family/messages/{msg_id}/played", headers=stranger_hdr).status_code == 404

    # Son can replay his own sent recording WITHOUT changing status to delivered or played
    son_replay = client.get(f"/api/v1/family/messages/{msg_id}/audio", headers=son_hdr)
    assert son_replay.status_code == status.HTTP_200_OK
    assert son_replay.content == wav
    assert son_replay.headers["x-voice-message-status"] == "sent"
    # Son CANNOT mark the mother's message as played
    assert client.post(f"/api/v1/family/messages/{msg_id}/played", headers=son_hdr).status_code == 404

    # Son can list his relationships and sent messages
    rels = client.get("/api/v1/family/relationships", headers=son_hdr)
    assert rels.status_code == status.HTTP_200_OK
    assert len(rels.json()["items"]) == 1
    assert rels.json()["items"][0]["elderly_name"] == "Lakshmi"

    sent = client.get("/api/v1/family/messages/sent", headers=son_hdr)
    assert sent.status_code == status.HTTP_200_OK
    assert sent.json()["total"] == 1
    assert sent.json()["unplayed_count"] == 1
    assert sent.json()["played_count"] == 0

    # Mother lists unread messages
    listed = client.get("/api/v1/family/messages?unread_only=true", headers=mother_hdr)
    assert listed.status_code == status.HTTP_200_OK
    assert listed.json()["total"] == 1
    assert listed.json()["unread_count"] == 1

    # Mother streams audio: exact original bytes preserved, sent -> delivered, NOT played!
    stream = client.get(f"/api/v1/family/messages/{msg_id}/audio", headers=mother_hdr)
    assert stream.status_code == status.HTTP_200_OK
    assert stream.content == wav
    assert stream.headers["x-voice-message-status"] == "delivered"
    assert stream.headers["cache-control"] == "no-store"

    meta = client.get(f"/api/v1/family/messages/{msg_id}", headers=mother_hdr).json()
    assert meta["status"] == "delivered"
    assert meta["played_at"] is None

    # Explicit playback ack transitions delivered -> played (idempotent on repeat)
    p1 = client.post(f"/api/v1/family/messages/{msg_id}/played", headers=mother_hdr)
    assert p1.status_code == status.HTTP_200_OK
    assert p1.json()["status"] == "played"
    assert p1.json()["played_at"] is not None

    p2 = client.post(f"/api/v1/family/messages/{msg_id}/played", headers=mother_hdr)
    assert p2.status_code == status.HTTP_200_OK
    assert p2.json()["played_at"] == p1.json()["played_at"]

    # No unread messages remain
    assert client.get("/api/v1/family/messages?unread_only=true", headers=mother_hdr).json()["unread_count"] == 0
    assert storage is not None


def test_audio_validation_rejects_bad_uploads(
    client: TestClient, tmp_path: Path
) -> None:
    _with_temp_storage(client, tmp_path)
    db = _get_test_db(client)
    _mother_id, son_id, _stranger_id, rel_id = _seed_family(db)
    db.close()
    son_hdr = {"X-User-Id": son_id}

    # Empty
    r_empty = client.post(
        "/api/v1/family/messages",
        files={"audio": ("e.wav", b"", "audio/wav")},
        data={"relationship_id": rel_id},
        headers=son_hdr,
    )
    assert r_empty.status_code == status.HTTP_400_BAD_REQUEST

    # Fake WAV magic bytes (text disguised as .wav)
    r_fake = client.post(
        "/api/v1/family/messages",
        files={"audio": ("fake.wav", b"not actually audio content", "audio/wav")},
        data={"relationship_id": rel_id},
        headers=son_hdr,
    )
    assert r_fake.status_code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE

    # Corrupted WAV header
    r_bad_wav = client.post(
        "/api/v1/family/messages",
        files={"audio": ("bad.wav", b"RIFF0000WAVEcorrupted", "audio/wav")},
        data={"relationship_id": rel_id},
        headers=son_hdr,
    )
    assert r_bad_wav.status_code == status.HTTP_400_BAD_REQUEST


def test_storage_path_traversal_and_missing_object(tmp_path: Path) -> None:
    storage = LocalAudioStorage(tmp_path / "store")
    with pytest.raises(AppError) as exc_trav:
        storage.put("../escape.wav", b"data")
    assert exc_trav.value.code == "invalid_storage_key"

    with pytest.raises(AppError) as exc_miss:
        storage.get("does-not-exist.wav")
    assert exc_miss.value.code == "audio_storage_missing"
    assert exc_miss.value.status_code == 404


def test_conversation_integration_kn_hi_en_and_no_message(
    db_session: Session, tmp_path: Path
) -> None:
    mother_id, son_id, _stranger_id, rel_id = _seed_family(db_session)
    upsert_memory(db_session, mother_id, "son_and_family", "son_name", "ಅರವಿಂದ್")
    storage = LocalAudioStorage(tmp_path / "orch_audio")
    settings = Settings(sakhie_mock_mode=True)
    orch = ConversationOrchestrator(settings)

    # No messages yet -> honest response
    none_res = asyncio.run(
        orch.process_turn(
            db_session,
            "ನನ್ನ ಮಗ ಏನಾದರೂ ಸಂದೇಶ ಕಳುಹಿಸಿದ್ದಾನಾ?",
            "kn-IN",
            mother_id,
            None,
            is_mock=True,
        )
    )
    assert none_res.chat_model == "family-message-resolver"
    assert none_res.family_message is not None
    assert none_res.family_message.available is False
    assert none_res.family_message.unread_count == 0

    # Son sends genuine recording
    msg, _replayed = create_voice_message(
        db_session, storage, settings, son_id, rel_id, _make_wav(0.5)
    )

    # Kannada check by son's name
    kn_res = asyncio.run(
        orch.process_turn(
            db_session,
            "ಅರವಿಂದ್ ನನಗೆ ಏನಾದರೂ ಹೇಳಿದ್ದಾನಾ?",
            "kn-IN",
            mother_id,
            none_res.session_id,
            is_mock=True,
        )
    )
    assert kn_res.family_message is not None
    assert kn_res.family_message.available is True
    assert kn_res.family_message.message_id == msg.id
    assert "ಅರವಿಂದ್" in kn_res.reply_text

    # Hindi check
    hi_res = asyncio.run(
        orch.process_turn(
            db_session,
            "क्या मेरे बेटे ने कोई संदेश भेजा है?",
            "hi-IN",
            mother_id,
            none_res.session_id,
            is_mock=True,
        )
    )
    assert hi_res.family_message is not None
    assert hi_res.family_message.available is True

    # English check
    en_res = asyncio.run(
        orch.process_turn(
            db_session,
            "Play my son's voice message.",
            "en-IN",
            mother_id,
            none_res.session_id,
            is_mock=True,
        )
    )
    assert en_res.family_message is not None
    assert en_res.family_message.available is True
    assert en_res.family_message.audio_endpoint == f"/api/v1/family/messages/{msg.id}/audio"

    # Ordinary conversation does NOT trigger family message resolver
    norm = asyncio.run(
        orch.process_turn(
            db_session,
            "How is the weather today?",
            "en-IN",
            mother_id,
            none_res.session_id,
            is_mock=True,
            mock_reply_text="Normal reply.",
        )
    )
    assert norm.chat_model == "mock-chat"
    assert norm.family_message is None
