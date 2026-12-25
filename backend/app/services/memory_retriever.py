"""Relevance-based personal memory retrieval using structured SQL filtering."""

import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import PersonalMemory

# Keyword hints linking natural references (EN/HI/KN) to memory keys/categories.
_QUERY_KEYWORD_HINTS: list[tuple[re.Pattern[str], set[str], set[str]]] = [
    (
        re.compile(r"\b(daughter|beti)\b|बेटी|ಮಗಳು|ಮಗಳ", re.I),
        {"people"},
        {"daughter_name"},
    ),
    (
        re.compile(r"\b(son|beta)\b|बेटा|बेटे|ಮಗ|ಮಗನ", re.I),
        {"people"},
        {"son_name"},
    ),
    (
        re.compile(r"\b(husband|wife|spouse)\b|पति|पत्नी|ಗಂಡ|ಹೆಂಡತಿ", re.I),
        {"people"},
        {"husband_name", "wife_name"},
    ),
    (
        re.compile(r"\b(call|phone|ring)\b|फोन|कॉल|ಫೋನ್|ಕರೆ", re.I),
        {"people"},
        set(),
    ),
    (
        re.compile(r"\b(bhajan|song|music|listen|play|morning|evening)\b|भजन|गाना|ಸುಪ್ರಭಾತ|ಭಜನೆ|ಹಾಡು", re.I),
        {"preferences", "routines"},
        {"favourite_bhajan", "morning_music_preference", "evening_music_preference"},
    ),
    (
        re.compile(r"\b(talk|speak|language|hindi|kannada|english)\b|बात|भाषा|ಮಾತನಾಡು|ಭಾಷೆ", re.I),
        {"preferences"},
        {"preferred_language"},
    ),
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _score_memory(memory: PersonalMemory, query: str, query_tokens: set[str]) -> int:
    score = 0
    key_tokens = {tok for tok in memory.key.lower().split("_") if len(tok) > 1}
    val_tokens = {tok for tok in re.findall(r"[^\s.,!?।]+", memory.value.lower()) if len(tok) > 1}

    # Direct token overlap
    score += 3 * len(query_tokens & key_tokens)
    score += 2 * len(query_tokens & val_tokens)

    # Multilingual hint rules
    for pattern, categories, keys in _QUERY_KEYWORD_HINTS:
        if pattern.search(query):
            if memory.key in keys:
                score += 6
            elif memory.category in categories:
                score += 2

    return score


def retrieve_relevant_memories(
    db: Session,
    user_id: str | None,
    query: str,
    limit: int = 5,
) -> list[PersonalMemory]:
    """Return only active memories relevant to the current utterance (never all memories)."""
    if not user_id or not query.strip():
        return []

    stmt = (
        select(PersonalMemory)
        .where(
            PersonalMemory.user_id == user_id,
            PersonalMemory.is_active.is_(True),
        )
        .order_by(PersonalMemory.updated_at.desc())
    )
    all_active = list(db.scalars(stmt).all())
    if not all_active:
        return []

    query_tokens = {tok for tok in re.findall(r"[^\s.,!?।]+", query.lower()) if len(tok) > 1}
    scored: list[tuple[int, PersonalMemory]] = []
    for memory in all_active:
        score = _score_memory(memory, query, query_tokens)
        if score > 0:
            scored.append((score, memory))

    if not scored:
        return []

    scored.sort(key=lambda item: (item[0], item[1].updated_at), reverse=True)
    selected = [mem for _, mem in scored[:limit]]

    now = _utcnow()
    for mem in selected:
        mem.last_accessed_at = now
    db.commit()
    return selected
