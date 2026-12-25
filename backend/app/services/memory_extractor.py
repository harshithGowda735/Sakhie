"""Safe, deterministic multilingual memory extraction with schema validation."""

import re

from pydantic import ValidationError

from app.core.logging import get_logger
from app.schemas.memory import ExtractedMemoryCandidate
from app.services.memory_service import contains_sensitive_content

logger = get_logger("sakhie.memory.extractor")

# Uncertainty / temporary phrasing disqualifies automatic long-term storage.
_UNCERTAIN_OR_TEMP_RE = re.compile(
    r"\b(maybe|perhaps|might|sometimes|today|tonight|tomorrow|right now|just now|temporarily)\b"
    r"|(शायद|आज|कल|अभी|कभी-कभी)"
    r"|(ಬಹುಶಃ|ಇಂದು|ನಾಳೆ|ಈಗ|ಕೆಲವೊಮ್ಮೆ)",
    re.I,
)

# Patterns return (category, key, captured_value_group_index, confidence).
_EXTRACTION_RULES: list[tuple[re.Pattern[str], str, str, float]] = [
    # English: people
    (
        re.compile(r"\bmy\s+daughter(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "people",
        "daughter_name",
        0.95,
    ),
    (
        re.compile(r"\bmy\s+son(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "people",
        "son_name",
        0.95,
    ),
    (
        re.compile(r"\bmy\s+husband(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "people",
        "husband_name",
        0.95,
    ),
    (
        re.compile(r"\bmy\s+wife(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "people",
        "wife_name",
        0.95,
    ),
    # Hindi: people (preserving original script name without translating)
    (
        re.compile(r"मेरी\s+बेटी\s+का\s+नाम\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)\s+है"),
        "people",
        "daughter_name",
        0.95,
    ),
    (
        re.compile(r"मेरे\s+बेटे\s+का\s+नाम\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)\s+है"),
        "people",
        "son_name",
        0.95,
    ),
    # Kannada: people (preserving original script name without translating)
    (
        re.compile(r"ನನ್ನ\s+ಮಗಳ\s+ಹೆಸರು\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)(?:[.,!?]|$)"),
        "people",
        "daughter_name",
        0.95,
    ),
    (
        re.compile(r"ನನ್ನ\s+ಮಗನ\s+ಹೆಸರು\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)(?:[.,!?]|$)"),
        "people",
        "son_name",
        0.95,
    ),
    # English: routines
    (
        re.compile(
            r"\bi\s+usually\s+listen\s+to\s+([A-Za-z\s]{3,50}?)\s+in\s+the\s+morning(?:[.,!?]|$)",
            re.I,
        ),
        "routines",
        "morning_music_preference",
        0.88,
    ),
    (
        re.compile(
            r"\bi\s+usually\s+listen\s+to\s+([A-Za-z\s]{3,50}?)\s+in\s+the\s+evening(?:[.,!?]|$)",
            re.I,
        ),
        "routines",
        "evening_music_preference",
        0.88,
    ),
    (
        re.compile(
            r"\bmy\s+favou?rite\s+(?:bhajan|song|music)\s+is\s+([A-Za-z0-9\s'-]{2,60}?)(?:[.,!?]|$)",
            re.I,
        ),
        "preferences",
        "favourite_bhajan",
        0.9,
    ),
]

_LANGUAGE_PREF_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bi\s+prefer\s+(?:speaking\s+in\s+|talking\s+in\s+)?kannada\b", re.I), "kn-IN"),
    (re.compile(r"\bi\s+prefer\s+(?:speaking\s+in\s+|talking\s+in\s+)?hindi\b", re.I), "hi-IN"),
    (re.compile(r"\bi\s+prefer\s+(?:speaking\s+in\s+|talking\s+in\s+)?english\b", re.I), "en-IN"),
    (re.compile(r"(मुझे\s+हिंदी\s+पसंद\s+है|हिंदी\s+में\s+बात\s+करो)"), "hi-IN"),
    (re.compile(r"(ನನಗೆ\s+ಕನ್ನಡ\s+ಇಷ್ಟ|ಕನ್ನಡದಲ್ಲಿ\s+ಮಾತನಾಡಿ)"), "kn-IN"),
]


def extract_memory_candidates(
    transcript: str,
    min_confidence: float = 0.75,
) -> list[ExtractedMemoryCandidate]:
    """Extract validated, non-sensitive long-term memory candidates from a transcript.

    - Never stores uncertain or temporary statements automatically.
    - Never stores passwords, OTPs, bank details, or sensitive attributes.
    - Marks low-confidence candidates as `needs_confirmation=True`.
    """
    text = transcript.strip()
    if not text:
        return []

    is_uncertain = bool(_UNCERTAIN_OR_TEMP_RE.search(text))
    candidates: list[ExtractedMemoryCandidate] = []
    seen_keys: set[tuple[str, str]] = set()

    for pattern, lang_code in _LANGUAGE_PREF_PATTERNS:
        if pattern.search(text):
            key_pair = ("preferences", "preferred_language")
            if key_pair not in seen_keys:
                seen_keys.add(key_pair)
                confidence = 0.6 if is_uncertain else 0.92
                try:
                    candidates.append(
                        ExtractedMemoryCandidate(
                            category="preferences",
                            key="preferred_language",
                            value=lang_code,
                            confidence=confidence,
                            evidence_text=text[:500],
                            needs_confirmation=is_uncertain or confidence < min_confidence,
                        )
                    )
                except ValidationError:
                    logger.warning("Skipped invalid extracted language preference candidate")

    for pattern, category, key, base_confidence in _EXTRACTION_RULES:
        match = pattern.search(text)
        if not match:
            continue
        raw_value = match.group(1).strip()
        if not raw_value:
            continue
        if contains_sensitive_content(key, raw_value) or contains_sensitive_content(key, text):
            logger.info("Blocked sensitive content from memory extraction (key=%s)", key)
            continue

        key_pair = (category, key)
        if key_pair in seen_keys:
            continue
        seen_keys.add(key_pair)

        confidence = min(base_confidence, 0.55) if is_uncertain else base_confidence
        try:
            candidates.append(
                ExtractedMemoryCandidate(
                    category=category,  # type: ignore[arg-type]
                    key=key,
                    value=raw_value,
                    confidence=confidence,
                    evidence_text=text[:500],
                    needs_confirmation=is_uncertain or confidence < min_confidence,
                )
            )
        except ValidationError:
            logger.warning("Skipped invalid extracted memory candidate (key=%s)", key)

    return candidates
