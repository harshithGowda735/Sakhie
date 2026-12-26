"""Stage 9B routes: son-managed family reminders + mother device synchronization."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.db.session import get_db
from app.schemas.family_reminders import (
    DeviceOccurrenceStatusUpdate,
    DeviceReminderSyncResponse,
    FamilyReminderCreateRequest,
    FamilyReminderListResponse,
    FamilyReminderOccurrenceResponse,
    FamilyReminderResponse,
    FamilyReminderUpdateRequest,
)
from app.services.family_reminder_service import (
    create_family_reminder,
    list_son_family_reminders,
    set_family_reminder_status,
    sync_device_reminders,
    update_device_occurrence_status,
    update_family_reminder,
)

router = APIRouter(tags=["family-reminders"])


# --- Son (caregiver) management routes ---

@router.post(
    "/family-reminders",
    response_model=FamilyReminderResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_create_family_reminder(
    payload: FamilyReminderCreateRequest,
    son_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyReminderResponse:
    return create_family_reminder(db=db, son_user_id=son_user_id, payload=payload)


@router.get("/family-reminders", response_model=FamilyReminderListResponse)
def get_family_reminders(
    son_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyReminderListResponse:
    items = list_son_family_reminders(db=db, son_user_id=son_user_id)
    return FamilyReminderListResponse(items=items, total=len(items))


@router.patch(
    "/family-reminders/{reminder_id}",
    response_model=FamilyReminderResponse,
)
def patch_family_reminder(
    reminder_id: str,
    payload: FamilyReminderUpdateRequest,
    son_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyReminderResponse:
    return update_family_reminder(
        db=db, son_user_id=son_user_id, reminder_id=reminder_id, payload=payload
    )


@router.post(
    "/family-reminders/{reminder_id}/pause",
    response_model=FamilyReminderResponse,
)
def post_pause_family_reminder(
    reminder_id: str,
    son_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyReminderResponse:
    return set_family_reminder_status(
        db=db, son_user_id=son_user_id, reminder_id=reminder_id, target_status="paused"
    )


@router.post(
    "/family-reminders/{reminder_id}/resume",
    response_model=FamilyReminderResponse,
)
def post_resume_family_reminder(
    reminder_id: str,
    son_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyReminderResponse:
    return set_family_reminder_status(
        db=db, son_user_id=son_user_id, reminder_id=reminder_id, target_status="active"
    )


@router.post(
    "/family-reminders/{reminder_id}/cancel",
    response_model=FamilyReminderResponse,
)
def post_cancel_family_reminder(
    reminder_id: str,
    son_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyReminderResponse:
    return set_family_reminder_status(
        db=db, son_user_id=son_user_id, reminder_id=reminder_id, target_status="cancelled"
    )


# --- Mother's Android device sync & delivery acknowledgement routes ---

@router.get("/device/reminders/sync", response_model=DeviceReminderSyncResponse)
def get_device_reminder_sync(
    mother_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> DeviceReminderSyncResponse:
    return sync_device_reminders(db=db, mother_user_id=mother_user_id)


@router.post(
    "/device/reminders/occurrences/{occurrence_id}/status",
    response_model=FamilyReminderOccurrenceResponse,
)
def post_device_occurrence_status(
    occurrence_id: str,
    payload: DeviceOccurrenceStatusUpdate,
    mother_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyReminderOccurrenceResponse:
    return update_device_occurrence_status(
        db=db,
        mother_user_id=mother_user_id,
        occurrence_id=occurrence_id,
        payload=payload,
    )
