"""Stage 4A tests: relationship-aware memory, confirmation workflow, and safeguards."""

import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.db.models import PendingMemory, User
from app.providers.sarvam_chat import build_sakhie_system_prompt
from app.services.conversation_orchestrator import ConversationOrchestrator
from app.services.memory_extractor import extract_memory_candidates
from app.services.memory_retriever import retrieve_relevant_memories
from app.services.memory_service import (
    create_pending_memory,
    expire_stale_pending_memories,
    list_memories,
    list_pending_memories,
    set_memory_preference,
    upsert_memory,
)


def test_son_identity_extraction_kannada() -> None:
    candidates = extract_memory_candidates("ನನ್ನ ಮಗ ಅರವಿಂದ್ ಅಮೆರಿಕಾದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ.")
    by_key = {c.key: c for c in candidates}
    assert "son_name" in by_key
    assert by_key["son_name"].category == "son_and_family"
    assert by_key["son_name"].value == "ಅರವಿಂದ್"
    assert "son_work_location" in by_key
    assert by_key["son_work_location"].value == "ಅಮೆರಿಕಾ"


def test_son_identity_extraction_hindi() -> None:
    candidates = extract_memory_candidates("मेरा बेटा अरविंद अमेरिका में काम करता है।")
    by_key = {c.key: c for c in candidates}
    assert "son_name" in by_key
    assert by_key["son_name"].category == "son_and_family"
    assert by_key["son_name"].value == "अरविंद"
    assert "son_work_location" in by_key
    assert by_key["son_work_location"].value == "अमेरिका"


def test_son_identity_extraction_english() -> None:
    candidates = extract_memory_candidates("My son Arvind works in America.")
    by_key = {c.key: c for c in candidates}
    assert "son_name" in by_key
    assert by_key["son_name"].category == "son_and_family"
    assert by_key["son_name"].value == "Arvind"
    assert "son_work_location" in by_key
    assert by_key["son_work_location"].value == "America"


def test_shared_memory_and_communication_preference_extraction() -> None:
    kn_trip = extract_memory_candidates("ನಾನು ಮತ್ತು ನನ್ನ ಮಗ ಮೈಸೂರಿಗೆ ಪ್ರವಾಸಕ್ಕೆ ಹೋಗಿದ್ದೆವು.")
    assert any(c.category == "shared_memories" and c.key == "family_trip" and c.value == "ಮೈಸೂರಿ" for c in kn_trip)

    en_trip = extract_memory_candidates("My son and I went to Mysuru.")
    assert any(c.category == "shared_memories" and c.key == "family_trip" and c.value == "Mysuru" for c in en_trip)

    call_pref = extract_memory_candidates("I prefer calling in the evening.")
    assert any(c.category == "communication_preferences" and c.key == "preferred_call_time" and c.value == "evening" for c in call_pref)

    voice_pref = extract_memory_candidates("I love hearing his voice messages.")
    assert any(c.category == "communication_preferences" and c.key == "prefers_voice_messages" for c in voice_pref)


def test_pending_confirmation_edit_confirm_reject_and_isolation(
    client: TestClient,
) -> None:
    owner = {"X-User-Id": "mother-1"}
    other = {"X-User-Id": "other-2"}

    # Uncertain Kannada statement creates a pending confirmation candidate
    orch = ConversationOrchestrator(Settings(sakhie_mock_mode=True))
    from app.db.session import get_db

    db_gen = client.app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        db.add(User(id="mother-1", name="mother-1", role="elderly", preferred_language="kn-IN"))
        db.commit()
        res = asyncio.run(
            orch.process_turn(
                db=db,
                transcript="ಬಹುಶಃ ನನ್ನ ಮಗನ ಹೆಸರು ಅರವಿಂದ್.",
                language_code="kn-IN",
                user_id="mother-1",
                session_id=None,
                is_mock=True,
                mock_reply_text="Okay.",
            )
        )
        assert res.extracted_memories_count == 0
        assert res.pending_confirmation_memories == 1

        # Unconfirmed memory MUST NOT be retrieved
        assert retrieve_relevant_memories(db, "mother-1", "ನನ್ನ ಮಗನ ಹೆಸರು ಏನು?") == []
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass

    # List pending confirmations via API
    pending_resp = client.get("/api/v1/memories/pending", headers=owner)
    assert pending_resp.status_code == status.HTTP_200_OK
    items = pending_resp.json()["items"]
    assert len(items) == 1
    pid = items[0]["id"]
    assert items[0]["prompt_text"] == "ನಿಮ್ಮ ಮಗನ ಹೆಸರು ಅರವಿಂದ್, ಸರಿ ತಾನೇ?"

    # Another user cannot access/edit/confirm/reject
    assert client.patch(f"/api/v1/memories/pending/{pid}", json={"value": "X"}, headers=other).status_code == status.HTTP_403_FORBIDDEN
    assert client.post(f"/api/v1/memories/pending/{pid}/confirm", headers=other).status_code == status.HTTP_403_FORBIDDEN
    assert client.post(f"/api/v1/memories/pending/{pid}/reject", headers=other).status_code == status.HTTP_403_FORBIDDEN

    # Edit before confirming
    edited = client.patch(
        f"/api/v1/memories/pending/{pid}",
        json={"value": "ಅರವಿಂದ್ ಕುಮಾರ್"},
        headers=owner,
    )
    assert edited.status_code == status.HTTP_200_OK
    assert edited.json()["value"] == "ಅರವಿಂದ್ ಕುಮಾರ್"

    # Confirm promotes into active PersonalMemory & family endpoint
    confirmed = client.post(f"/api/v1/memories/pending/{pid}/confirm", headers=owner)
    assert confirmed.status_code == status.HTTP_200_OK
    assert confirmed.json()["pending"]["status"] == "confirmed"
    assert confirmed.json()["memory"]["value"] == "ಅರವಿಂದ್ ಕುಮಾರ್"

    family = client.get("/api/v1/memories/family", headers=owner)
    assert family.status_code == status.HTTP_200_OK
    assert family.json()["total"] == 1
    assert family.json()["items"][0]["value"] == "ಅರವಿಂದ್ ಕುಮಾರ್"


def test_pending_rejection_never_activates_and_avoids_reasking_confirmed(
    db_session: Session,
) -> None:
    db_session.add(User(id="m2", name="m2", role="elderly", preferred_language="kn-IN"))
    db_session.commit()
    p = create_pending_memory(
        db_session,
        user_id="m2",
        category="son_and_family",
        key="son_name",
        value="Arvind",
        confidence=0.5,
        prompt_text="Is your son's name Arvind?",
    )
    assert p is not None

    from app.services.memory_service import reject_pending_memory

    rejected = reject_pending_memory(db_session, p.id, "m2")
    assert rejected.status == "rejected"
    assert list_memories(db_session, "m2")[1] == 0

    # Once confirmed, identical value does NOT create another pending row
    upsert_memory(db_session, "m2", "son_and_family", "son_name", "Arvind")
    dup = create_pending_memory(
        db_session,
        user_id="m2",
        category="son_and_family",
        key="son_name",
        value="Arvind",
        confidence=0.5,
    )
    assert dup is None


def test_confirmed_retrieval_and_no_invented_travel_dates(db_session: Session) -> None:
    db_session.add(User(id="m3", name="m3", role="elderly", preferred_language="kn-IN"))
    db_session.commit()
    upsert_memory(db_session, "m3", "son_and_family", "son_name", "ಅರವಿಂದ್")
    upsert_memory(db_session, "m3", "shared_memories", "family_trip", "ಮೈಸೂರು")

    son_hits = retrieve_relevant_memories(db_session, "m3", "ನನ್ನ ಮಗನ ಹೆಸರು ಏನು?")
    assert any(m.key == "son_name" and m.value == "ಅರವಿಂದ್" for m in son_hits)

    trip_hits = retrieve_relevant_memories(
        db_session, "m3", "ನಾನು ಮತ್ತು ನನ್ನ ಮಗ ಎಲ್ಲಿ ಪ್ರವಾಸಕ್ಕೆ ಹೋಗಿದ್ದೆವು?"
    )
    assert any(m.key == "family_trip" and m.value == "ಮೈಸೂರು" for m in trip_hits)

    # No travel-return date is stored — retrieval must not invent one
    assert all(m.key != "arrival_date" for m in trip_hits)

    prompt = build_sakhie_system_prompt("kn-IN")
    assert "never pretend to be the user's son" in prompt.lower()
    assert "unconfirmed memories" in prompt.lower()
    assert "never invent" in prompt.lower()


def test_memory_disabled_skips_both_confirmed_and_pending(db_session: Session) -> None:
    db_session.add(User(id="opt-out", name="opt-out", role="elderly", preferred_language="kn-IN"))
    db_session.commit()
    set_memory_preference(db_session, "opt-out", memory_enabled=False)
    orch = ConversationOrchestrator(Settings(sakhie_mock_mode=True))
    res = asyncio.run(
        orch.process_turn(
            db=db_session,
            transcript="ಬಹುಶಃ ನನ್ನ ಮಗನ ಹೆಸರು ಅರವಿಂದ್.",
            language_code="kn-IN",
            user_id="opt-out",
            session_id=None,
            is_mock=True,
            mock_reply_text="Okay.",
        )
    )
    assert res.extracted_memories_count == 0
    assert res.pending_confirmation_memories == 0
    assert list_memories(db_session, "opt-out")[1] == 0
    assert list_pending_memories(db_session, "opt-out")[1] == 0


def test_stale_pending_memory_expires_and_sensitive_rejected(
    db_session: Session,
) -> None:
    db_session.add_all([
        User(id="u-sec", name="u-sec", role="elderly", preferred_language="en-IN"),
        User(id="u-exp", name="u-exp", role="elderly", preferred_language="en-IN"),
    ])
    db_session.commit()
    with pytest.raises(AppError) as exc:
        create_pending_memory(
            db_session, "u-sec", "son_and_family", "bank_pin", "1234", 0.5
        )
    assert exc.value.code == "sensitive_memory_rejected"

    p = create_pending_memory(
        db_session, "u-exp", "emotional_context", "comforting_topic", "childhood stories", 0.5
    )
    assert p is not None
    p.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()

    expired_count = expire_stale_pending_memories(db_session, "u-exp")
    assert expired_count == 1
    assert db_session.get(PendingMemory, p.id).status == "expired"
