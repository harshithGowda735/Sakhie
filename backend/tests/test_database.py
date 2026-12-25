"""Tests for database connectivity and initial foundation models."""

from sqlalchemy.orm import Session

from app.db.models import (
    ConversationEvent,
    ConversationSession,
    Device,
    FamilyRelationship,
    User,
)
from app.db.session import check_db_connectivity


def test_database_connectivity(db_session: Session) -> None:
    assert check_db_connectivity(db_session) is True


def test_foundation_models_roundtrip(db_session: Session) -> None:
    elderly = User(
        name="Lakshmi",
        role="elderly",
        preferred_language="kn-IN",
    )
    caregiver = User(
        name="Rahul",
        role="caregiver",
        preferred_language="en-IN",
    )
    db_session.add_all([elderly, caregiver])
    db_session.flush()

    relationship = FamilyRelationship(
        elderly_user_id=elderly.id,
        caregiver_user_id=caregiver.id,
        relationship_label="son",
        is_primary_contact=True,
    )
    device = Device(
        user_id=elderly.id,
        device_name="Redmi Note",
        platform="android",
        pairing_status="paired",
    )
    db_session.add_all([relationship, device])
    db_session.flush()

    session = ConversationSession(
        user_id=elderly.id,
        device_id=device.id,
        language_code="kn-IN",
        is_mock=True,
    )
    db_session.add(session)
    db_session.flush()

    event = ConversationEvent(
        session_id=session.id,
        event_type="mock_turn",
        summary_text="Mock Kannada greeting",
        language_code="kn-IN",
        is_mock=True,
    )
    db_session.add(event)
    db_session.commit()

    fetched_session = db_session.get(ConversationSession, session.id)
    assert fetched_session is not None
    assert fetched_session.user_id == elderly.id
    assert len(fetched_session.events) == 1
    assert fetched_session.events[0].summary_text == "Mock Kannada greeting"
