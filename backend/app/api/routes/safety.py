"""Stage 10A API routes: trusted contacts, help requests, and family safety events."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.db.session import get_db
from app.schemas.safety import (
    HelpRequestCreateRequest,
    HelpRequestEventPayload,
    HelpRequestListResponse,
    HelpRequestResponse,
    TrustedContactCreateRequest,
    TrustedContactListResponse,
    TrustedContactResponse,
    TrustedContactUpdateRequest,
)
from app.services.safety_service import (
    cancel_help_request,
    confirm_help_request,
    create_help_request,
    create_trusted_contact,
    delete_trusted_contact,
    list_family_safety_events,
    list_mother_help_requests,
    list_trusted_contacts,
    record_help_event,
    update_trusted_contact,
)

router = APIRouter(tags=["safety"])


@router.get("/trusted-contacts", response_model=TrustedContactListResponse)
def get_trusted_contacts(
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TrustedContactListResponse:
    items = list_trusted_contacts(db=db, user_id=user_id)
    return TrustedContactListResponse(items=items, total=len(items))


@router.post(
    "/trusted-contacts",
    response_model=TrustedContactResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_trusted_contact(
    payload: TrustedContactCreateRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TrustedContactResponse:
    return create_trusted_contact(db=db, user_id=user_id, payload=payload)


@router.patch("/trusted-contacts/{contact_id}", response_model=TrustedContactResponse)
def patch_trusted_contact(
    contact_id: str,
    payload: TrustedContactUpdateRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> TrustedContactResponse:
    return update_trusted_contact(
        db=db, user_id=user_id, contact_id=contact_id, payload=payload
    )


@router.delete("/trusted-contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_trusted_contact(
    contact_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> None:
    delete_trusted_contact(db=db, user_id=user_id, contact_id=contact_id)


@router.post(
    "/safety/help-requests",
    response_model=HelpRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_help_request(
    payload: HelpRequestCreateRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> HelpRequestResponse:
    return create_help_request(db=db, mother_user_id=user_id, payload=payload)


@router.get("/safety/help-requests", response_model=HelpRequestListResponse)
def get_help_requests(
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> HelpRequestListResponse:
    items = list_mother_help_requests(db=db, mother_user_id=user_id)
    return HelpRequestListResponse(items=items, total=len(items))


@router.post("/safety/help-requests/{request_id}/confirm", response_model=HelpRequestResponse)
def post_confirm_help_request(
    request_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> HelpRequestResponse:
    return confirm_help_request(db=db, mother_user_id=user_id, request_id=request_id)


@router.post("/safety/help-requests/{request_id}/cancel", response_model=HelpRequestResponse)
def post_cancel_help_request(
    request_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> HelpRequestResponse:
    return cancel_help_request(db=db, mother_user_id=user_id, request_id=request_id)


@router.post("/safety/help-requests/{request_id}/events", response_model=HelpRequestResponse)
def post_help_request_event(
    request_id: str,
    payload: HelpRequestEventPayload,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> HelpRequestResponse:
    return record_help_event(
        db=db, mother_user_id=user_id, request_id=request_id, payload=payload
    )


@router.get("/family/safety-events", response_model=HelpRequestListResponse)
def get_family_safety_events(
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> HelpRequestListResponse:
    items = list_family_safety_events(db=db, caregiver_user_id=user_id)
    return HelpRequestListResponse(items=items, total=len(items))
