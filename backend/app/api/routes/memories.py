"""Personal memory management and consent preference routes."""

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
)
from app.services.memory_service import (
    get_memory_preference,
    get_owned_memory,
    list_memories,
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


@router.get("", response_model=MemoryListResponse)
def get_memories(
    category: MemoryCategory | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_id: str = Depends(require_dev_user_id),
) -> MemoryListResponse:
    """List active personal memories owned by the active user."""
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
