"""Tests for memory extraction, retrieval, CRUD, consent, and security safeguards."""

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import User
from app.schemas.memory import MemoryUpdateRequest
from app.services.memory_extractor import extract_memory_candidates
from app.services.memory_retriever import retrieve_relevant_memories
from app.services.memory_service import (
    set_memory_preference,
    soft_delete_memory,
    upsert_memory,
)


def test_extracts_multilingual_explicit_facts_and_preferences() -> None:
    en = extract_memory_candidates("My daughter's name is Ananya.")
    assert len(en) == 1
    assert en[0].category == "people"
    assert en[0].key == "daughter_name"
    assert en[0].value == "Ananya"
    assert en[0].needs_confirmation is False

    hi = extract_memory_candidates("मेरी बेटी का नाम अनन्या है।")
    assert len(hi) == 1
    assert hi[0].key == "daughter_name"
    assert hi[0].value == "अनन्या"

    kn = extract_memory_candidates("ನನ್ನ ಮಗಳ ಹೆಸರು ಅನನ್ಯ.")
    assert len(kn) == 1
    assert kn[0].key == "daughter_name"
    assert kn[0].value == "ಅನನ್ಯ"

    pref = extract_memory_candidates("I prefer speaking in Kannada.")
    assert len(pref) == 1
    assert pref[0].category == "preferences"
    assert pref[0].key == "preferred_language"
    assert pref[0].value == "kn-IN"

    routine = extract_memory_candidates(
        "I usually listen to devotional music in the morning."
    )
    assert len(routine) == 1
    assert routine[0].category == "routines"
    assert routine[0].key == "morning_music_preference"


def test_ambiguous_or_temporary_statements_require_confirmation() -> None:
    candidates = extract_memory_candidates("Maybe I prefer speaking in Hindi today.")
    assert len(candidates) == 1
    assert candidates[0].needs_confirmation is True


def _seed_user(db: Session, user_id: str) -> None:
    if db.get(User, user_id) is None:
        db.add(User(id=user_id, name=user_id, role="elderly", preferred_language="kn-IN"))
        db.commit()


def test_sensitive_information_excluded_from_extraction_and_storage(
    db_session: Session,
) -> None:
    _seed_user(db_session, "u1")
    assert extract_memory_candidates("My OTP is 123456.") == []
    assert extract_memory_candidates("My daughter's name is password 123456.") == []

    with pytest.raises(AppError) as exc1:
        upsert_memory(db_session, "u1", "important_facts", "bank_pin", "4321")
    assert exc1.value.code == "sensitive_memory_rejected"

    with pytest.raises(AppError) as exc2:
        upsert_memory(db_session, "u1", "important_facts", "note", "My OTP is 987654")
    assert exc2.value.code == "sensitive_memory_rejected"


def test_duplicate_prevention_retrieval_and_soft_delete(db_session: Session) -> None:
    _seed_user(db_session, "u1")
    m1 = upsert_memory(db_session, "u1", "people", "daughter_name", "Ananya")
    m2 = upsert_memory(db_session, "u1", "people", "daughter_name", "Ananya Rao")
    assert m1.id == m2.id
    assert m2.value == "Ananya Rao"

    upsert_memory(db_session, "u1", "preferences", "preferred_language", "kn-IN")

    # Query about daughter retrieves daughter_name (not unrelated language preference)
    hits = retrieve_relevant_memories(
        db_session, "u1", "Can you help me call my daughter?"
    )
    assert [m.key for m in hits] == ["daughter_name"]
    assert hits[0].last_accessed_at is not None

    # Soft delete removes memory from retrieval
    soft_delete_memory(db_session, m1.id, "u1")
    after_del = retrieve_relevant_memories(
        db_session, "u1", "Can you help me call my daughter?"
    )
    assert after_del == []


def test_memory_apis_consent_correction_delete_and_isolation(
    client: TestClient,
) -> None:
    # Enable/disable preference
    headers_a = {"X-User-Id": "mem-user-a"}
    headers_b = {"X-User-Id": "mem-user-b"}

    pref = client.get("/api/v1/memories/preferences", headers=headers_a)
    assert pref.status_code == status.HTTP_200_OK
    assert pref.json()["memory_enabled"] is True

    updated_pref = client.patch(
        "/api/v1/memories/preferences",
        json={"memory_enabled": False},
        headers=headers_a,
    )
    assert updated_pref.status_code == status.HTTP_200_OK
    assert updated_pref.json()["memory_enabled"] is False

    # Seed a memory via service using override DB
    from app.db.session import get_db

    db_gen = client.app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        mem = upsert_memory(db, "mem-user-a", "people", "daughter_name", "Ananya")
        mem_id = mem.id
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass

    # User A can list, get, patch, and delete
    listed = client.get("/api/v1/memories?category=people", headers=headers_a)
    assert listed.status_code == status.HTTP_200_OK
    assert listed.json()["total"] == 1

    # User B cannot access User A's memory
    assert (
        client.get(f"/api/v1/memories/{mem_id}", headers=headers_b).status_code
        == status.HTTP_403_FORBIDDEN
    )
    assert (
        client.patch(
            f"/api/v1/memories/{mem_id}",
            json={"value": "Hacked"},
            headers=headers_b,
        ).status_code
        == status.HTTP_403_FORBIDDEN
    )
    assert (
        client.delete(f"/api/v1/memories/{mem_id}", headers=headers_b).status_code
        == status.HTTP_403_FORBIDDEN
    )

    # User A corrects and then soft-deletes
    patched = client.patch(
        f"/api/v1/memories/{mem_id}",
        json={"value": "Ananya Sharma"},
        headers=headers_a,
    )
    assert patched.status_code == status.HTTP_200_OK
    assert patched.json()["value"] == "Ananya Sharma"

    deleted = client.delete(f"/api/v1/memories/{mem_id}", headers=headers_a)
    assert deleted.status_code == status.HTTP_200_OK
    assert deleted.json()["is_active"] is False

    # Deleted memory no longer returned
    assert (
        client.get(f"/api/v1/memories/{mem_id}", headers=headers_a).status_code
        == status.HTTP_404_NOT_FOUND
    )
