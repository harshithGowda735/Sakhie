"""Relevance-based relationship memory retrieval (confirmed active memories only)."""

import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import PersonalMemory

_QUERY_KEYWORD_HINTS: list[tuple[re.Pattern[str], set[str], set[str]]] = [
    (
        re.compile(r"\b(son|beta|boy)\b|बेटा|बेटे|ಮಗ|ಮಗನ|ಅವನು", re.I),
        {"son_and_family", "people"},
        {"son_name", "son_work_location", "son_preferred_address"},
    ),
    (
        re.compile(r"\b(work|job|office|live|city|country)\b|काम|रहता|ಕೆಲಸ|ಎಲ್ಲಿ", re.I),
        {"son_and_family"},
        {"son_work_location"},
    ),
    (
        re.compile(r"\b(daughter|beti)\b|बेटी|ಮಗಳು|ಮಗಳ", re.I),
        {"people", "son_and_family"},
        {"daughter_name"},
    ),
    (
        re.compile(r"\b(husband|wife|spouse)\b|पति|पत्नी|ಗಂಡ|ಹೆಂಡತಿ", re.I),
        {"people", "son_and_family"},
        {"husband_name", "wife_name"},
    ),
    (
        re.compile(
            r"\b(trip|travel|went|visit|celebrat|festival|tradition|story|remember)\b"
            r"|यात्रा|त्योहार|कहानी|ಪ್ರವಾಸ|ಹೋಗಿದ್ದೆವು|ಹಬ್ಬ|ಕಥೆ|ನೆನಪು",
            re.I,
        ),
        {"shared_memories"},
        {"family_trip", "family_celebration"},
    ),
    (
        re.compile(r"\b(call|phone|ring|voice\s+message)\b|फोन|कॉल|ಫೋನ್|ಕರೆ", re.I),
        {"communication_preferences", "son_and_family", "people"},
        {"preferred_call_time", "prefers_voice_messages", "son_name"},
    ),
    (
        re.compile(r"\b(miss|comfort|enjoy|childhood)\b|याद|बचपन|ನೆನಪು|ಬಾಲ್ಯ|ಇಷ್ಟ", re.I),
        {"emotional_context", "shared_memories"},
        {"comforting_topic", "missing_occasion"},
    ),
    (
        re.compile(r"\b(bhajan|song|music|listen|play|morning|evening)\b|भजन|गाना|ಸುಪ್ರಭಾತ|ಭಜನೆ|ಹಾಡು", re.I),
        {"preferences", "routines"},
        {"favourite_bhajan", "morning_music_preference", "evening_music_preference"},
    ),
    (
        re.compile(r"\b(talk|speak|language|hindi|kannada|english)\b|बात|भाषा|ಮಾತನಾಡು|ಭಾಷೆ", re.I),
        {"preferences", "communication_preferences"},
        {"preferred_language"},
    ),
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _score_memory(memory: PersonalMemory, query: str, query_tokens: set[str]) -> int:
    score = 0
    key_tokens = {tok for tok in memory.key.lower().split("_") if len(tok) > 1}
    val_tokens = {tok for tok in re.findall(r"[^\s.,!?।]+", memory.value.lower()) if len(tok) > 1}

    score += 3 * len(query_tokens & key_tokens)
    score += 2 * len(query_tokens & val_tokens)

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
    """Return ONLY confirmed active memories relevant to the current utterance.

    Pending, rejected, expired, and soft-deleted memories are never returned.
    """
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
