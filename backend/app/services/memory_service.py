"""Personal memory CRUD, pending confirmation workflow, consent, and safeguards."""

import re
from datetime import datetime, timedelta, timezone

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import MemoryPreference, PendingMemory, PersonalMemory
from app.schemas.memory import (
    MemoryCategory,
    MemoryUpdateRequest,
    PendingMemoryEditRequest,
    PendingMemoryStatus,
)

# Reject secrets, credentials, financial identifiers, and sensitive health diagnoses.
_SENSITIVE_VALUE_PATTERNS = [
    re.compile(r"\b(otp|password|passcode|pin|cvv|secret|api[_\s-]?key|token)\b", re.I),
    re.compile(r"\b(bank\s+account|account\s+number|card\s+number|ifsc|aadhaar|pan\s+card)\b", re.I),
    re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}(?:[\s-]?\d{4})?\b"),  # 12-16 digit card/ID
    re.compile(r"\b\d{6}\b"),  # 6-digit OTP-like code
    re.compile(r"(पासवर्ड|ओटीपी|बैंक\s+खाता|पिन|कार्ड\s+नंबर)"),
    re.compile(r"(ಪಾಸ್‌ವರ್ಡ್|ಪಾಸ್ವರ್ಡ್|ಒಟಿಪಿ|ಬ್ಯಾಂಕ್\s+ಖಾತೆ|ಪಿನ್)"),
]

_SENSITIVE_KEY_TERMS = {
    "password", "otp", "pin", "cvv", "bank", "account", "card",
    "credential", "token", "secret", "aadhaar", "pan", "diagnosis",
    "disease", "religion", "political", "caste",
}

DEFAULT_PENDING_TTL_DAYS = 14


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_memory_key(raw_key: str) -> str:
    """Normalize a memory key to lowercase snake_case."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", raw_key.strip().lower()).strip("_")
    return cleaned[:120]


def contains_sensitive_content(key: str, value: str) -> bool:
    """Return True if a memory key or value appears to hold sensitive secrets/attributes."""
    key_lower = key.lower()
    if any(term in key_lower for term in _SENSITIVE_KEY_TERMS):
        return True
    return any(pattern.search(value) for pattern in _SENSITIVE_VALUE_PATTERNS)


def get_memory_preference(db: Session, user_id: str) -> MemoryPreference:
    """Return a user's memory consent preference (defaulting to enabled=True)."""
    pref = db.get(MemoryPreference, user_id)
    if pref is None:
        return MemoryPreference(
            user_id=user_id,
            memory_enabled=True,
            updated_at=_utcnow(),
        )
    return pref


def set_memory_preference(
    db: Session,
    user_id: str,
    memory_enabled: bool,
) -> MemoryPreference:
    """Persist a user's choice to enable or disable future memory collection."""
    pref = db.get(MemoryPreference, user_id)
    now = _utcnow()
    if pref is None:
        pref = MemoryPreference(
            user_id=user_id,
            memory_enabled=memory_enabled,
            updated_at=now,
        )
        db.add(pref)
    else:
        pref.memory_enabled = memory_enabled
        pref.updated_at = now
    db.commit()
    db.refresh(pref)
    return pref


def upsert_memory(
    db: Session,
    user_id: str,
    category: MemoryCategory,
    key: str,
    value: str,
    confidence: float = 1.0,
    evidence_text: str | None = None,
    source_session_id: str | None = None,
    source_event_id: str | None = None,
) -> PersonalMemory:
    """Create a confirmed active memory or update an existing (user, category, key)."""
    norm_key = normalize_memory_key(key)
    cleaned_value = value.strip()
    if not norm_key or not cleaned_value:
        raise AppError(
            code="invalid_memory",
            message="Memory key and value must not be empty.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    if contains_sensitive_content(norm_key, cleaned_value):
        raise AppError(
            code="sensitive_memory_rejected",
            message="Sensitive credentials, financial details, or restricted attributes cannot be stored in memory.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    existing = db.scalar(
        select(PersonalMemory).where(
            PersonalMemory.user_id == user_id,
            PersonalMemory.category == category,
            PersonalMemory.key == norm_key,
        )
    )
    now = _utcnow()
    if existing is not None:
        existing.value = cleaned_value
        existing.confidence = confidence
        existing.evidence_text = evidence_text
        existing.source_session_id = source_session_id
        existing.source_event_id = source_event_id
        existing.is_active = True
        existing.deleted_at = None
        existing.updated_at = now
        db.commit()
        db.refresh(existing)
        return existing

    memory = PersonalMemory(
        user_id=user_id,
        category=category,
        key=norm_key,
        value=cleaned_value,
        confidence=confidence,
        evidence_text=evidence_text,
        source_session_id=source_session_id,
        source_event_id=source_event_id,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)
    return memory


def get_owned_memory(
    db: Session,
    memory_id: str,
    user_id: str,
    include_deleted: bool = False,
) -> PersonalMemory:
    """Fetch a memory record and enforce strict user ownership."""
    memory = db.get(PersonalMemory, memory_id)
    if memory is None or (not include_deleted and not memory.is_active):
        raise AppError(
            code="memory_not_found",
            message="Memory not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if memory.user_id != user_id:
        raise AppError(
            code="forbidden_memory_access",
            message="You do not have access to this memory.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return memory


def list_memories(
    db: Session,
    user_id: str,
    category: MemoryCategory | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[PersonalMemory], int]:
    """List confirmed active memories for a user with optional category filter and pagination."""
    conditions = [
        PersonalMemory.user_id == user_id,
        PersonalMemory.is_active.is_(True),
    ]
    if category is not None:
        conditions.append(PersonalMemory.category == category)

    total = db.scalar(select(func.count(PersonalMemory.id)).where(*conditions)) or 0
    stmt = (
        select(PersonalMemory)
        .where(*conditions)
        .order_by(PersonalMemory.updated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all()), int(total)


def get_confirmed_family_memories(
    db: Session,
    user_id: str,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[PersonalMemory], int]:
    """Return confirmed active relationship memories (`son_and_family` and `people`)."""
    conditions = [
        PersonalMemory.user_id == user_id,
        PersonalMemory.is_active.is_(True),
        PersonalMemory.category.in_(["son_and_family", "people"]),
    ]
    total = db.scalar(select(func.count(PersonalMemory.id)).where(*conditions)) or 0
    stmt = (
        select(PersonalMemory)
        .where(*conditions)
        .order_by(PersonalMemory.updated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all()), int(total)


def update_memory(
    db: Session,
    memory_id: str,
    user_id: str,
    payload: MemoryUpdateRequest,
) -> PersonalMemory:
    """Update/correct an existing active memory owned by the user."""
    memory = get_owned_memory(db=db, memory_id=memory_id, user_id=user_id)
    new_category = payload.category or memory.category
    new_key = normalize_memory_key(payload.key) if payload.key is not None else memory.key
    new_value = payload.value.strip() if payload.value is not None else memory.value

    if contains_sensitive_content(new_key, new_value):
        raise AppError(
            code="sensitive_memory_rejected",
            message="Sensitive credentials, financial details, or restricted attributes cannot be stored in memory.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    memory.category = new_category
    memory.key = new_key
    memory.value = new_value
    memory.confidence = 1.0  # Explicit user correction
    memory.updated_at = _utcnow()
    db.commit()
    db.refresh(memory)
    return memory


def soft_delete_memory(
    db: Session,
    memory_id: str,
    user_id: str,
) -> PersonalMemory:
    """Soft-delete a memory so it is immediately excluded from retrieval."""
    memory = get_owned_memory(db=db, memory_id=memory_id, user_id=user_id)
    now = _utcnow()
    memory.is_active = False
    memory.deleted_at = now
    memory.updated_at = now
    db.commit()
    db.refresh(memory)
    return memory


# --- Pending Memory Confirmation Workflow (Stage 4A) ---


def expire_stale_pending_memories(db: Session, user_id: str) -> int:
    """Mark stale pending memory candidates past their expiration timestamp as expired."""
    now = _utcnow()
    stmt = select(PendingMemory).where(
        PendingMemory.user_id == user_id,
        PendingMemory.status == "pending",
        PendingMemory.expires_at < now,
    )
    stale = list(db.scalars(stmt).all())
    for row in stale:
        row.status = "expired"
        row.resolved_at = now
        row.updated_at = now
    if stale:
        db.commit()
    return len(stale)


def create_pending_memory(
    db: Session,
    user_id: str,
    category: MemoryCategory,
    key: str,
    value: str,
    confidence: float,
    evidence_text: str | None = None,
    prompt_text: str | None = None,
    source_session_id: str | None = None,
    source_event_id: str | None = None,
    ttl_days: int = DEFAULT_PENDING_TTL_DAYS,
) -> PendingMemory | None:
    """Create or refresh a pending confirmation candidate.

    Returns None if an identical active confirmed memory already exists
    (avoiding repeatedly asking about already confirmed facts).
    """
    norm_key = normalize_memory_key(key)
    cleaned_value = value.strip()
    if not norm_key or not cleaned_value:
        raise AppError(
            code="invalid_memory",
            message="Pending memory key and value must not be empty.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    if contains_sensitive_content(norm_key, cleaned_value):
        raise AppError(
            code="sensitive_memory_rejected",
            message="Sensitive credentials, financial details, or restricted attributes cannot be stored in memory.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    already_confirmed = db.scalar(
        select(PersonalMemory).where(
            PersonalMemory.user_id == user_id,
            PersonalMemory.category == category,
            PersonalMemory.key == norm_key,
            PersonalMemory.is_active.is_(True),
        )
    )
    if already_confirmed is not None and already_confirmed.value.strip().lower() == cleaned_value.lower():
        return None

    now = _utcnow()
    expires_at = now + timedelta(days=ttl_days)

    existing_pending = db.scalar(
        select(PendingMemory).where(
            PendingMemory.user_id == user_id,
            PendingMemory.category == category,
            PendingMemory.key == norm_key,
            PendingMemory.status == "pending",
        )
    )
    if existing_pending is not None:
        existing_pending.value = cleaned_value
        existing_pending.confidence = confidence
        existing_pending.evidence_text = evidence_text
        existing_pending.prompt_text = prompt_text
        existing_pending.source_session_id = source_session_id
        existing_pending.source_event_id = source_event_id
        existing_pending.updated_at = now
        existing_pending.expires_at = expires_at
        db.commit()
        db.refresh(existing_pending)
        return existing_pending

    pending = PendingMemory(
        user_id=user_id,
        category=category,
        key=norm_key,
        value=cleaned_value,
        evidence_text=evidence_text,
        prompt_text=prompt_text,
        confidence=confidence,
        status="pending",
        source_session_id=source_session_id,
        source_event_id=source_event_id,
        created_at=now,
        updated_at=now,
        expires_at=expires_at,
    )
    db.add(pending)
    db.commit()
    db.refresh(pending)
    return pending


def get_owned_pending_memory(
    db: Session,
    pending_id: str,
    user_id: str,
) -> PendingMemory:
    """Fetch a pending memory record and enforce strict user ownership."""
    pending = db.get(PendingMemory, pending_id)
    if pending is None:
        raise AppError(
            code="pending_memory_not_found",
            message="Pending memory not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if pending.user_id != user_id:
        raise AppError(
            code="forbidden_memory_access",
            message="You do not have access to this pending memory.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return pending


def list_pending_memories(
    db: Session,
    user_id: str,
    status_filter: PendingMemoryStatus | None = "pending",
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[PendingMemory], int]:
    """List pending memory candidates after expiring stale entries."""
    expire_stale_pending_memories(db, user_id)
    conditions = [PendingMemory.user_id == user_id]
    if status_filter is not None:
        conditions.append(PendingMemory.status == status_filter)

    total = db.scalar(select(func.count(PendingMemory.id)).where(*conditions)) or 0
    stmt = (
        select(PendingMemory)
        .where(*conditions)
        .order_by(PendingMemory.updated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all()), int(total)


def edit_pending_memory(
    db: Session,
    pending_id: str,
    user_id: str,
    payload: PendingMemoryEditRequest,
) -> PendingMemory:
    """Edit a pending memory candidate prior to confirmation."""
    pending = get_owned_pending_memory(db, pending_id, user_id)
    if pending.status != "pending":
        raise AppError(
            code="pending_memory_not_editable",
            message="Only pending memory candidates can be edited.",
            status_code=status.HTTP_409_CONFLICT,
        )
    new_category = payload.category or pending.category
    new_key = normalize_memory_key(payload.key) if payload.key is not None else pending.key
    new_value = payload.value.strip() if payload.value is not None else pending.value

    if contains_sensitive_content(new_key, new_value):
        raise AppError(
            code="sensitive_memory_rejected",
            message="Sensitive credentials, financial details, or restricted attributes cannot be stored in memory.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    pending.category = new_category
    pending.key = new_key
    pending.value = new_value
    pending.updated_at = _utcnow()
    db.commit()
    db.refresh(pending)
    return pending


def confirm_pending_memory(
    db: Session,
    pending_id: str,
    user_id: str,
) -> tuple[PendingMemory, PersonalMemory]:
    """Confirm a pending candidate and promote it to active PersonalMemory."""
    pending = get_owned_pending_memory(db, pending_id, user_id)
    if pending.status != "pending":
        raise AppError(
            code="pending_memory_already_resolved",
            message=f"Pending memory is already {pending.status}.",
            status_code=status.HTTP_409_CONFLICT,
        )

    memory = upsert_memory(
        db=db,
        user_id=user_id,
        category=pending.category,  # type: ignore[arg-type]
        key=pending.key,
        value=pending.value,
        confidence=1.0,
        evidence_text=pending.evidence_text,
        source_session_id=pending.source_session_id,
        source_event_id=pending.source_event_id,
    )
    now = _utcnow()
    pending.status = "confirmed"
    pending.confirmed_memory_id = memory.id
    pending.resolved_at = now
    pending.updated_at = now
    db.commit()
    db.refresh(pending)
    return pending, memory


def reject_pending_memory(
    db: Session,
    pending_id: str,
    user_id: str,
) -> PendingMemory:
    """Reject a pending candidate without promoting it to active memory."""
    pending = get_owned_pending_memory(db, pending_id, user_id)
    if pending.status != "pending":
        raise AppError(
            code="pending_memory_already_resolved",
            message=f"Pending memory is already {pending.status}.",
            status_code=status.HTTP_409_CONFLICT,
        )
    now = _utcnow()
    pending.status = "rejected"
    pending.resolved_at = now
    pending.updated_at = now
    db.commit()
    db.refresh(pending)
    return pending
