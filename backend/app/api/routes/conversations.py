"""Conversation session management routes."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.conversation import (
    ConversationMessageListResponse,
    ConversationMessageResponse,
    ConversationSessionCreateRequest,
    ConversationSessionListResponse,
    ConversationSessionResponse,
)
from app.services.conversation_history import (
    create_session,
    end_session,
    get_owned_session,
    list_session_messages,
    list_sessions,
)

router = APIRouter(prefix="/conversations/sessions", tags=["conversations"])


@router.post(
    "",
    response_model=ConversationSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation_session(
    payload: ConversationSessionCreateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    user_id: str = Depends(require_dev_user_id),
) -> ConversationSessionResponse:
    """Create a persistent conversation session scoped to the active user."""
    session = create_session(
        db=db,
        user_id=user_id,
        language_code=payload.language_code,
        is_mock=settings.sakhie_mock_mode,
        device_id=payload.device_id,
    )
    db.commit()
    db.refresh(session)
    return ConversationSessionResponse.model_validate(session)


@router.get("", response_model=ConversationSessionListResponse)
def get_conversation_sessions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> ConversationSessionListResponse:
    """List paginated conversation sessions belonging to the active user."""
    items, total = list_sessions(db=db, user_id=user_id, limit=limit, offset=offset)
    return ConversationSessionListResponse(
        items=[ConversationSessionResponse.model_validate(s) for s in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{session_id}", response_model=ConversationSessionResponse)
def get_conversation_session(
    session_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> ConversationSessionResponse:
    """Retrieve a single owned conversation session."""
    session = get_owned_session(db=db, session_id=session_id, user_id=user_id)
    return ConversationSessionResponse.model_validate(session)


@router.get("/{session_id}/messages", response_model=ConversationMessageListResponse)
def get_conversation_messages(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> ConversationMessageListResponse:
    """List paginated messages for an owned conversation session."""
    items, total = list_session_messages(
        db=db,
        session_id=session_id,
        user_id=user_id,
        limit=limit,
        offset=offset,
    )
    return ConversationMessageListResponse(
        session_id=session_id,
        items=[ConversationMessageResponse.model_validate(m) for m in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/{session_id}/end", response_model=ConversationSessionResponse)
def end_conversation_session(
    session_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> ConversationSessionResponse:
    """End an active conversation session owned by the active user."""
    session = end_session(db=db, session_id=session_id, user_id=user_id)
    return ConversationSessionResponse.model_validate(session)
