"""Stage 9A medicine reminder CRUD, confirmation, responses, and consent-gated family views."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.db.session import get_db
from app.schemas.medicine import (
    MedicineOccurrenceListResponse,
    MedicineOccurrenceRespondRequest,
    MedicineReminderCreateRequest,
    MedicineReminderListResponse,
    MedicineReminderOccurrenceResponse,
    MedicineReminderResponse,
    MedicineReminderUpdateRequest,
)
from app.services.medicine_service import (
    confirm_medicine_reminder,
    create_medicine_reminder,
    list_family_medicine_reminders,
    list_reminder_occurrences,
    list_user_reminders,
    respond_to_occurrence,
    set_reminder_status,
    update_medicine_reminder,
)

router = APIRouter(tags=["medicine-reminders"])


@router.post(
    "/medicine-reminders",
    response_model=MedicineReminderResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_create_reminder(
    payload: MedicineReminderCreateRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderResponse:
    return create_medicine_reminder(db=db, user_id=user_id, payload=payload)


@router.get("/medicine-reminders", response_model=MedicineReminderListResponse)
def get_reminders(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderListResponse:
    items, total = list_user_reminders(db=db, user_id=user_id, limit=limit, offset=offset)
    return MedicineReminderListResponse(items=items, total=total, limit=limit, offset=offset)


@router.post(
    "/medicine-reminders/{reminder_id}/confirm",
    response_model=MedicineReminderResponse,
)
def post_confirm_reminder(
    reminder_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderResponse:
    return confirm_medicine_reminder(db=db, reminder_id=reminder_id, user_id=user_id)


@router.patch(
    "/medicine-reminders/{reminder_id}",
    response_model=MedicineReminderResponse,
)
def patch_reminder(
    reminder_id: str,
    payload: MedicineReminderUpdateRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderResponse:
    return update_medicine_reminder(
        db=db, reminder_id=reminder_id, user_id=user_id, payload=payload
    )


@router.post(
    "/medicine-reminders/{reminder_id}/pause",
    response_model=MedicineReminderResponse,
)
def post_pause_reminder(
    reminder_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderResponse:
    return set_reminder_status(
        db=db, reminder_id=reminder_id, user_id=user_id, target_status="paused"
    )


@router.post(
    "/medicine-reminders/{reminder_id}/resume",
    response_model=MedicineReminderResponse,
)
def post_resume_reminder(
    reminder_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderResponse:
    return set_reminder_status(
        db=db, reminder_id=reminder_id, user_id=user_id, target_status="active"
    )


@router.post(
    "/medicine-reminders/{reminder_id}/cancel",
    response_model=MedicineReminderResponse,
)
def post_cancel_reminder(
    reminder_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderResponse:
    return set_reminder_status(
        db=db, reminder_id=reminder_id, user_id=user_id, target_status="cancelled"
    )


@router.get(
    "/medicine-reminders/{reminder_id}/occurrences",
    response_model=MedicineOccurrenceListResponse,
)
def get_occurrences(
    reminder_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineOccurrenceListResponse:
    items = list_reminder_occurrences(db=db, reminder_id=reminder_id, user_id=user_id)
    return MedicineOccurrenceListResponse(items=items, total=len(items))


@router.post(
    "/medicine-reminders/occurrences/{occurrence_id}/respond",
    response_model=MedicineReminderOccurrenceResponse,
)
def post_respond_occurrence(
    occurrence_id: str,
    payload: MedicineOccurrenceRespondRequest,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderOccurrenceResponse:
    return respond_to_occurrence(
        db=db, occurrence_id=occurrence_id, user_id=user_id, payload=payload
    )


@router.get("/family/medicine-reminders", response_model=MedicineReminderListResponse)
def get_family_reminders(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    caregiver_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> MedicineReminderListResponse:
    items, total = list_family_medicine_reminders(
        db=db, caregiver_user_id=caregiver_user_id, limit=limit, offset=offset
    )
    return MedicineReminderListResponse(items=items, total=total, limit=limit, offset=offset)
