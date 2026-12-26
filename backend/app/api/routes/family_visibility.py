"""Authorized read/review endpoints for family conversation history, activity timeline, and payment requests.

All endpoints enforce verified ``FamilyRelationship`` ownership.
Knowing a user ID does NOT grant access to another user's conversations or activity.
Payment decisions in Stage 6 NEVER execute financial transactions.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.db.session import get_db
from app.schemas.family_visibility import (
    FamilyActivityListResponse,
    FamilyConversationDetailResponse,
    FamilyConversationListResponse,
    PaymentRequestDecisionPayload,
    PaymentRequestListResponse,
    PaymentRequestResponse,
)
from app.services.family_visibility_service import (
    decide_payment_request,
    get_family_conversation_detail,
    list_family_activity,
    list_family_conversations,
    list_payment_requests,
)

router = APIRouter(prefix="/family", tags=["family-visibility"])


@router.get("/conversations", response_model=FamilyConversationListResponse)
def get_family_conversations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyConversationListResponse:
    """List paginated conversation sessions for linked mothers (newest activity first)."""
    items, total = list_family_conversations(
        db=db,
        caregiver_user_id=caregiver_user_id,
        limit=limit,
        offset=offset,
    )
    return FamilyConversationListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/conversations/{session_id}",
    response_model=FamilyConversationDetailResponse,
)
def get_family_conversation(
    session_id: str,
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyConversationDetailResponse:
    """Retrieve chronological transcript and linked activities for an authorized session."""
    return get_family_conversation_detail(
        db=db,
        caregiver_user_id=caregiver_user_id,
        session_id=session_id,
    )


@router.get("/activity", response_model=FamilyActivityListResponse)
def get_family_activity(
    status: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyActivityListResponse:
    """List paginated chronological activity events for authorized relationships."""
    items, total = list_family_activity(
        db=db,
        caregiver_user_id=caregiver_user_id,
        status_filter=status,
        limit=limit,
        offset=offset,
    )
    return FamilyActivityListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/payment-requests", response_model=PaymentRequestListResponse)
def get_family_payment_requests(
    status: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> PaymentRequestListResponse:
    """List tracked payment requests for authorized relationships (never auto-executed)."""
    items, total, pending_count = list_payment_requests(
        db=db,
        caregiver_user_id=caregiver_user_id,
        status_filter=status,
        limit=limit,
        offset=offset,
    )
    return PaymentRequestListResponse(
        items=items,
        total=total,
        pending_count=pending_count,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/payment-requests/{request_id}/decision",
    response_model=PaymentRequestResponse,
)
def post_payment_request_decision(
    request_id: str,
    payload: PaymentRequestDecisionPayload,
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> PaymentRequestResponse:
    """Record a caregiver review decision (does NOT execute any payment)."""
    return decide_payment_request(
        db=db,
        caregiver_user_id=caregiver_user_id,
        request_id=request_id,
        decision=payload.decision,
        note=payload.note,
    )
