"""Stage 8B travel discovery, quote, safe mother-only booking, and consent-gated family views."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.db.session import get_db
from app.schemas.travel import (
    TravelActionListResponse,
    TravelActionResponse,
    TravelConfirmRequest,
    TravelQuoteRequest,
    TravelSearchRequest,
)
from app.services.travel_service import (
    cancel_travel_action,
    confirm_and_book_ride,
    get_user_travel_action,
    list_family_travel_actions,
    list_user_travel_actions,
    refresh_travel_quote,
    search_travel,
)

router = APIRouter(tags=["travel"])


@router.post("/travel/search", response_model=TravelActionResponse)
def post_travel_search(
    payload: TravelSearchRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TravelActionResponse:
    return search_travel(db=db, user_id=user_id, payload=payload)


@router.get("/travel/actions", response_model=TravelActionListResponse)
def get_travel_actions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TravelActionListResponse:
    items, total = list_user_travel_actions(
        db=db, user_id=user_id, limit=limit, offset=offset
    )
    return TravelActionListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/travel/actions/{action_id}", response_model=TravelActionResponse)
def get_travel_action(
    action_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TravelActionResponse:
    return get_user_travel_action(db=db, action_id=action_id, user_id=user_id)


@router.post("/travel/actions/{action_id}/quote", response_model=TravelActionResponse)
def post_travel_quote(
    action_id: str,
    payload: TravelQuoteRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TravelActionResponse:
    return refresh_travel_quote(
        db=db, action_id=action_id, user_id=user_id, payload=payload
    )


@router.post("/travel/actions/{action_id}/confirm", response_model=TravelActionResponse)
def post_travel_confirm(
    action_id: str,
    payload: TravelConfirmRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TravelActionResponse:
    return confirm_and_book_ride(
        db=db, action_id=action_id, user_id=user_id, payload=payload
    )


@router.post("/travel/actions/{action_id}/cancel", response_model=TravelActionResponse)
def post_travel_cancel(
    action_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TravelActionResponse:
    return cancel_travel_action(db=db, action_id=action_id, user_id=user_id)


@router.get("/family/travel-actions", response_model=TravelActionListResponse)
def get_family_travel_actions(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TravelActionListResponse:
    items, total = list_family_travel_actions(
        db=db, caregiver_user_id=caregiver_user_id, limit=limit, offset=offset
    )
    return TravelActionListResponse(items=items, total=total, limit=limit, offset=offset)
