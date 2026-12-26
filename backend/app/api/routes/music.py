"""Stage 8A API routes for music action delivery, Android acks, and family visibility."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.db.session import get_db
from app.schemas.music import (
    MusicActionAckRequest,
    MusicActionListResponse,
    MusicActionPayload,
)
from app.services.music_action_service import (
    acknowledge_music_action,
    get_user_music_action,
    list_family_music_actions,
    list_user_music_actions,
)

router = APIRouter(tags=["music"])


@router.get("/music/actions", response_model=MusicActionListResponse)
def get_music_actions(
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MusicActionListResponse:
    items, total = list_user_music_actions(
        db=db,
        user_id=user_id,
        status_filter=status,
        limit=limit,
        offset=offset,
    )
    return MusicActionListResponse(
        items=items, total=total, limit=limit, offset=offset
    )


@router.get("/music/actions/{action_id}", response_model=MusicActionPayload)
def get_music_action(
    action_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MusicActionPayload:
    return get_user_music_action(db=db, action_id=action_id, user_id=user_id)


@router.post("/music/actions/{action_id}/ack", response_model=MusicActionPayload)
def post_music_action_ack(
    action_id: str,
    payload: MusicActionAckRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MusicActionPayload:
    return acknowledge_music_action(
        db=db,
        action_id=action_id,
        user_id=user_id,
        payload=payload,
    )


@router.get("/family/music-actions", response_model=MusicActionListResponse)
def get_family_music_actions(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MusicActionListResponse:
    items, total = list_family_music_actions(
        db=db,
        caregiver_user_id=caregiver_user_id,
        limit=limit,
        offset=offset,
    )
    return MusicActionListResponse(
        items=items, total=total, limit=limit, offset=offset
    )
