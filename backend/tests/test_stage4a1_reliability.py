"""Stage 4A.1 tests: pronoun extraction, spoken confirmation, and user provisioning."""

import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.api.deps import ensure_user_exists
from app.core.config import Settings
from app.core.exceptions import AppError
from app.db.models import PendingMemory, User
from app.services.conversation_history import create_session
from app.services.conversation_orchestrator import ConversationOrchestrator
from app.services.memory_extractor import extract_memory_candidates
from app.services.memory_retriever import retrieve_relevant_memories
from app.services.memory_service import (
    create_pending_memory,
    list_memories,
    list_pending_memories,
)


def _seed(db: Session, uid: str) -> None:
    if db.get(User, uid) is None:
        db.add(User(id=uid, name=uid, role="elderly", preferred_language="kn-IN"))
        db.commit()


def test_exact_two_sentence_kannada_extraction() -> None:
    text = "ನನ್ನ ಮಗನ ಹೆಸರು ಅರವಿಂದ್. ಅವನು ಅಮೆರಿಕಾದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ."
    candidates = extract_memory_candidates(text)
    by_key = {(c.category, c.key): c.value for c in candidates}
    assert by_key[("son_and_family", "son_name")] == "ಅರವಿಂದ್"
    assert by_key[("son_and_family", "son_work_location")] == "ಅಮೆರಿಕಾ"


def test_hindi_and_english_two_sentence_pronoun_extraction() -> None:
    hi = extract_memory_candidates("मेरे बेटे का नाम अरविंद है। वह अमेरिका में काम करता है।")
    hi_map = {(c.category, c.key): c.value for c in hi}
    assert hi_map[("son_and_family", "son_name")] == "अरविंद"
    assert hi_map[("son_and_family", "son_work_location")] == "अमेरिका"

    en = extract_memory_candidates("My son's name is Arvind. He works in America.")
    en_map = {(c.category, c.key): c.value for c in en}
    assert en_map[("son_and_family", "son_name")] == "Arvind"
    assert en_map[("son_and_family", "son_work_location")] == "America"


def test_ambiguous_or_competing_pronoun_not_extracted() -> None:
    # No antecedent
    assert extract_memory_candidates("ಅವನು ಅಮೆರಿಕಾದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ.") == []
    # Competing male antecedent (husband mentioned between son and pronoun)
    competing = extract_memory_candidates(
        "My son's name is Arvind. My husband called. He works in America."
    )
    assert all(c.key != "son_work_location" for c in competing)


def test_spoken_confirmation_kannada_hindi_english(db_session: Session) -> None:
    orch = ConversationOrchestrator(Settings(sakhie_mock_mode=True))

    # Kannada confirm: ಹೌದು.
    _seed(db_session, "kn-yes")
    t1 = asyncio.run(
        orch.process_turn(
            db_session,
            "ಬಹುಶಃ ನನ್ನ ಮಗನ ಹೆಸರು ಅರವಿಂದ್.",
            "kn-IN",
            "kn-yes",
            None,
            is_mock=True,
            mock_reply_text="ಸರಿ.",
        )
    )
    assert t1.pending_confirmation_memories == 1
    assert t1.confirmation_prompt == "ನಿಮ್ಮ ಮಗನ ಹೆಸರು ಅರವಿಂದ್, ಸರಿ ತಾನೇ?"

    t2 = asyncio.run(
        orch.process_turn(
            db_session, "ಹೌದು.", "kn-IN", "kn-yes", t1.session_id, is_mock=True
        )
    )
    assert t2.extracted_memories_count == 1
    assert t2.chat_model == "confirmation-resolver"
    hits = retrieve_relevant_memories(db_session, "kn-yes", "ನನ್ನ ಮಗನ ಹೆಸರು ಏನು?")
    assert any(h.key == "son_name" and h.value == "ಅರವಿಂದ್" for h in hits)

    # Hindi reject: नहीं।
    _seed(db_session, "hi-no")
    h1 = asyncio.run(
        orch.process_turn(
            db_session,
            "शायद मेरे बेटे का नाम अरविंद है।",
            "hi-IN",
            "hi-no",
            None,
            is_mock=True,
            mock_reply_text="ठीक है।",
        )
    )
    assert h1.pending_confirmation_memories == 1
    h2 = asyncio.run(
        orch.process_turn(
            db_session, "नहीं।", "hi-IN", "hi-no", h1.session_id, is_mock=True
        )
    )
    assert h2.extracted_memories_count == 0
    assert list_memories(db_session, "hi-no")[1] == 0

    # English confirm + idempotency replay
    _seed(db_session, "en-yes")
    e1 = asyncio.run(
        orch.process_turn(
            db_session,
            "Maybe my son's name is Arvind.",
            "en-IN",
            "en-yes",
            None,
            is_mock=True,
            mock_reply_text="Got it.",
        )
    )
    e2 = asyncio.run(
        orch.process_turn(
            db_session,
            "Yes.",
            "en-IN",
            "en-yes",
            e1.session_id,
            is_mock=True,
            idempotency_key="confirm-once",
        )
    )
    assert e2.extracted_memories_count == 1
    e2_replay = asyncio.run(
        orch.process_turn(
            db_session,
            "Yes.",
            "en-IN",
            "en-yes",
            e1.session_id,
            is_mock=True,
            idempotency_key="confirm-once",
        )
    )
    assert e2_replay.replayed is True


def test_unrelated_yes_and_ambiguous_confirmation_and_expiration(
    db_session: Session,
) -> None:
    _seed(db_session, "safe-u")
    # Create pending row NOT attached to this session
    p = create_pending_memory(
        db_session, "safe-u", "son_and_family", "son_name", "Arvind", 0.5
    )
    assert p is not None
    orch = ConversationOrchestrator(Settings(sakhie_mock_mode=True))

    # Unrelated "ಹೌದು." with no active prompt MUST NOT confirm p
    t = asyncio.run(
        orch.process_turn(
            db_session, "ಹೌದು.", "kn-IN", "safe-u", None, is_mock=True, mock_reply_text="normal"
        )
    )
    assert t.chat_model == "mock-chat"
    assert db_session.get(PendingMemory, p.id).status == "pending"
    assert list_memories(db_session, "safe-u")[1] == 0

    # Attach explicitly, send ambiguous reply -> stays pending
    session = create_session(db_session, "safe-u", "en-IN", is_mock=True)
    session.awaiting_pending_memory_id = p.id
    db_session.commit()
    amb = asyncio.run(
        orch.process_turn(
            db_session, "maybe later", "en-IN", "safe-u", session.id, is_mock=True
        )
    )
    assert amb.chat_model == "confirmation-resolver"
    assert db_session.get(PendingMemory, p.id).status == "pending"

    # Expire it, next turn clears pointer safely and runs normal conversation
    p.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()
    after_exp = asyncio.run(
        orch.process_turn(
            db_session, "Yes.", "en-IN", "safe-u", session.id, is_mock=True, mock_reply_text="normal"
        )
    )
    assert after_exp.chat_model == "mock-chat"
    assert db_session.get(PendingMemory, p.id).status == "expired"


def test_user_provisioning_dev_vs_production(db_session: Session) -> None:
    dev_settings = Settings(app_env="development", sakhie_mock_mode=True)
    u1 = ensure_user_exists(db_session, "dev-auto-1", dev_settings)
    u1_again = ensure_user_exists(db_session, "dev-auto-1", dev_settings)
    assert u1.id == u1_again.id

    prod_settings = Settings(
        app_env="production",
        sakhie_mock_mode=True,
        auth_jwt_secret="test-production-jwt-secret-at-least-32-chars",
    )
    with pytest.raises(AppError) as exc:
        ensure_user_exists(db_session, "unknown-prod-user", prod_settings)
    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.code == "user_not_provisioned"
