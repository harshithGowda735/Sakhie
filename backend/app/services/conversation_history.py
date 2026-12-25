"""Persistent conversation session management and turn history."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import ConversationEvent, ConversationSession


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def create_session(
    db: Session,
    user_id: str | None,
    language_code: str,
    is_mock: bool,
    device_id: str | None = None,
    session_id: str | None = None,
) -> ConversationSession:
    """Create and persist a new active conversation session."""
    now = _utcnow()
    session = ConversationSession(
        id=session_id or str(uuid4()),
        user_id=user_id,
        device_id=device_id,
        language_code=language_code,
        status="active",
        is_mock=is_mock,
        started_at=now,
        last_activity_at=now,
    )
    db.add(session)
    db.flush()
    return session


def get_owned_session(
    db: Session,
    session_id: str,
    user_id: str | None,
) -> ConversationSession:
    """Fetch a session and enforce strict user ownership."""
    session = db.get(ConversationSession, session_id)
    if session is None:
        raise AppError(
            code="session_not_found",
            message="Conversation session not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if session.user_id is not None and session.user_id != user_id:
        raise AppError(
            code="forbidden_session_access",
            message="You do not have access to this conversation session.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    if session.user_id is None and user_id is not None:
        raise AppError(
            code="forbidden_session_access",
            message="You do not have access to this conversation session.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return session


def resolve_or_create_session(
    db: Session,
    session_id: str | None,
    user_id: str | None,
    language_code: str,
    is_mock: bool,
) -> ConversationSession:
    """Resume an existing owned session or create a new one."""
    if not session_id:
        return create_session(
            db=db,
            user_id=user_id,
            language_code=language_code,
            is_mock=is_mock,
        )

    existing = db.get(ConversationSession, session_id)
    if existing is None:
        return create_session(
            db=db,
            user_id=user_id,
            language_code=language_code,
            is_mock=is_mock,
            session_id=session_id,
        )

    owned = get_owned_session(db=db, session_id=session_id, user_id=user_id)
    if owned.status == "ended":
        raise AppError(
            code="session_ended",
            message="This conversation session has already ended. Start a new session.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return owned


def list_sessions(
    db: Session,
    user_id: str,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[ConversationSession], int]:
    """List sessions owned by the given user with pagination."""
    total = db.scalar(
        select(func.count(ConversationSession.id)).where(
            ConversationSession.user_id == user_id
        )
    ) or 0
    stmt = (
        select(ConversationSession)
        .where(ConversationSession.user_id == user_id)
        .order_by(ConversationSession.last_activity_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all()), int(total)


def list_session_messages(
    db: Session,
    session_id: str,
    user_id: str,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[ConversationEvent], int]:
    """List paginated messages belonging to an owned session."""
    get_owned_session(db=db, session_id=session_id, user_id=user_id)
    total = db.scalar(
        select(func.count(ConversationEvent.id)).where(
            ConversationEvent.session_id == session_id
        )
    ) or 0
    stmt = (
        select(ConversationEvent)
        .where(ConversationEvent.session_id == session_id)
        .order_by(ConversationEvent.created_at.asc(), ConversationEvent.sequence_number.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all()), int(total)


def end_session(
    db: Session,
    session_id: str,
    user_id: str,
) -> ConversationSession:
    """Mark an owned conversation session as ended."""
    session = get_owned_session(db=db, session_id=session_id, user_id=user_id)
    if session.status != "ended":
        now = _utcnow()
        session.status = "ended"
        session.ended_at = now
        session.last_activity_at = now
        db.commit()
        db.refresh(session)
    return session


def get_recent_messages(
    db: Session,
    session_id: str,
    window: int,
) -> list[ConversationEvent]:
    """Return the most recent user/assistant messages ordered oldest-to-newest."""
    stmt = (
        select(ConversationEvent)
        .where(
            ConversationEvent.session_id == session_id,
            ConversationEvent.event_type.in_(["user_turn", "assistant_turn"]),
        )
        .order_by(ConversationEvent.sequence_number.desc(), ConversationEvent.created_at.desc())
        .limit(window)
    )
    return list(reversed(db.scalars(stmt).all()))


def find_turn_by_idempotency_key(
    db: Session,
    session_id: str,
    idempotency_key: str,
) -> tuple[ConversationEvent, ConversationEvent] | None:
    """Return existing (user_event, assistant_event) pair if key was already processed."""
    user_key = f"{idempotency_key}:user"
    assistant_key = f"{idempotency_key}:assistant"
    user_event = db.scalar(
        select(ConversationEvent).where(
            ConversationEvent.session_id == session_id,
            ConversationEvent.idempotency_key == user_key,
        )
    )
    assistant_event = db.scalar(
        select(ConversationEvent).where(
            ConversationEvent.session_id == session_id,
            ConversationEvent.idempotency_key == assistant_key,
        )
    )
    if user_event and assistant_event:
        return user_event, assistant_event
    return None


def persist_conversation_turn(
    db: Session,
    session: ConversationSession,
    language_code: str,
    user_text: str,
    assistant_text: str,
    is_mock: bool,
    idempotency_key: str | None = None,
) -> tuple[ConversationEvent, ConversationEvent]:
    """Persist a user/assistant turn pair atomically and update session activity."""
    max_seq = db.scalar(
        select(func.max(ConversationEvent.sequence_number)).where(
            ConversationEvent.session_id == session.id
        )
    )
    next_seq = (max_seq or 0) + 1
    now = _utcnow()

    user_event = ConversationEvent(
        session_id=session.id,
        event_type="mock_turn" if is_mock else "user_turn",
        role="user",
        summary_text=user_text,
        language_code=language_code,
        idempotency_key=f"{idempotency_key}:user" if idempotency_key else None,
        sequence_number=next_seq,
        is_mock=is_mock,
        created_at=now,
    )
    assistant_event = ConversationEvent(
        session_id=session.id,
        event_type="mock_assistant_turn" if is_mock else "assistant_turn",
        role="assistant",
        summary_text=assistant_text,
        language_code=language_code,
        idempotency_key=f"{idempotency_key}:assistant" if idempotency_key else None,
        sequence_number=next_seq + 1,
        is_mock=is_mock,
        created_at=now,
    )
    session.language_code = language_code
    session.last_activity_at = now
    db.add_all([user_event, assistant_event])
    db.commit()
    db.refresh(user_event)
    db.refresh(assistant_event)
    return user_event, assistant_event
