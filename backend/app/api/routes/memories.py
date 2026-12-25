"""Relationship-aware personal memory, confirmation workflow, and consent routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.db.session import get_db
from app.schemas.memory import (
    MemoryCategory,
    MemoryListResponse,
    MemoryPreferenceResponse,
    MemoryPreferenceUpdateRequest,
    MemoryResponse,
    MemoryUpdateRequest,
    PendingMemoryConfirmResponse,
    PendingMemoryEditRequest,
    PendingMemoryListResponse,
    PendingMemoryResponse,
    PendingMemoryStatus,
)
from app.services.memory_service import (
    confirm_pending_memory,
    edit_pending_memory,
    get_confirmed_family_memories,
    get_memory_preference,
    get_owned_memory,
    list_memories,
    list_pending_memories,
    reject_pending_memory,
    set_memory_preference,
    soft_delete_memory,
    update_memory,
)

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("/preferences", response_model=MemoryPreferenceResponse)
def read_memory_preferences(
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryPreferenceResponse:
    """Return whether future automatic memory collection is enabled for the user."""
    pref = get_memory_preference(db=db, user_id=user_id)
    return MemoryPreferenceResponse(
        user_id=pref.user_id,
        memory_enabled=pref.memory_enabled,
        updated_at=pref.updated_at,
    )


@router.patch("/preferences", response_model=MemoryPreferenceResponse)
def update_memory_preferences(
    payload: MemoryPreferenceUpdateRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryPreferenceResponse:
    """Enable or disable future automatic personal memory collection."""
    pref = set_memory_preference(
        db=db,
        user_id=user_id,
        memory_enabled=payload.memory_enabled,
    )
    return MemoryPreferenceResponse(
        user_id=pref.user_id,
        memory_enabled=pref.memory_enabled,
        updated_at=pref.updated_at,
    )


@router.get("/family", response_model=MemoryListResponse)
def get_family_memories(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryListResponse:
    """Retrieve confirmed family relationship memories (`son_and_family` and `people`)."""
    items, total = get_confirmed_family_memories(
        db=db, user_id=user_id, limit=limit, offset=offset
    )
    return MemoryListResponse(
        items=[MemoryResponse.model_validate(m) for m in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/pending", response_model=PendingMemoryListResponse)
def get_pending_memories(
    status_filter: PendingMemoryStatus | None = Query(default="pending", alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> PendingMemoryListResponse:
    """List pending confirmation memory candidates (expires stale entries first)."""
    items, total = list_pending_memories(
        db=db,
        user_id=user_id,
        status_filter=status_filter,
        limit=limit,
        offset=offset,
    )
    return PendingMemoryListResponse(
        items=[PendingMemoryResponse.model_validate(p) for p in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/pending/{pending_id}", response_model=PendingMemoryResponse)
def patch_pending_memory(
    pending_id: str,
    payload: PendingMemoryEditRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> PendingMemoryResponse:
    """Edit a pending memory candidate before confirming it."""
    pending = edit_pending_memory(
        db=db, pending_id=pending_id, user_id=user_id, payload=payload
    )
    return PendingMemoryResponse.model_validate(pending)


@router.post("/pending/{pending_id}/confirm", response_model=PendingMemoryConfirmResponse)
def post_confirm_pending_memory(
    pending_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> PendingMemoryConfirmResponse:
    """Confirm a pending memory candidate and promote it to active PersonalMemory."""
    pending, memory = confirm_pending_memory(
        db=db, pending_id=pending_id, user_id=user_id
    )
    return PendingMemoryConfirmResponse(
        pending=PendingMemoryResponse.model_validate(pending),
        memory=MemoryResponse.model_validate(memory),
    )


@router.post("/pending/{pending_id}/reject", response_model=PendingMemoryResponse)
def post_reject_pending_memory(
    pending_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> PendingMemoryResponse:
    """Reject a pending memory candidate without adding it to active memories."""
    pending = reject_pending_memory(
        db=db, pending_id=pending_id, user_id=user_id
    )
    return PendingMemoryResponse.model_validate(pending)


@router.get("", response_model=MemoryListResponse)
def get_memories(
    category: MemoryCategory | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryListResponse:
    """List confirmed active personal memories owned by the active user."""
    items, total = list_memories(
        db=db,
        user_id=user_id,
        category=category,
        limit=limit,
        offset=offset,
    )
    return MemoryListResponse(
        items=[MemoryResponse.model_validate(m) for m in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{memory_id}", response_model=MemoryResponse)
def get_memory(
    memory_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryResponse:
    """Retrieve a single active personal memory owned by the active user."""
    memory = get_owned_memory(db=db, memory_id=memory_id, user_id=user_id)
    return MemoryResponse.model_validate(memory)


@router.patch("/{memory_id}", response_model=MemoryResponse)
def patch_memory(
    memory_id: str,
    payload: MemoryUpdateRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryResponse:
    """Correct or update an existing personal memory owned by the active user."""
    memory = update_memory(db=db, memory_id=memory_id, user_id=user_id, payload=payload)
    return MemoryResponse.model_validate(memory)


@router.delete("/{memory_id}", response_model=MemoryResponse)
def delete_memory(
    memory_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryResponse:
    """Soft-delete a personal memory so it is no longer available to retrieval."""
    memory = soft_delete_memory(db=db, memory_id=memory_id, user_id=user_id)
    return MemoryResponse.model_validate(memory)
