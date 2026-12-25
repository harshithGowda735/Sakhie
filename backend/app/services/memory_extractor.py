"""Safe, deterministic multilingual relationship-aware memory extraction."""

import re

from pydantic import ValidationError

from app.core.logging import get_logger
from app.schemas.memory import ExtractedMemoryCandidate
from app.services.memory_service import contains_sensitive_content

logger = get_logger("sakhie.memory.extractor")

# Uncertainty / temporary phrasing routes candidates into the pending confirmation queue.
_UNCERTAIN_OR_TEMP_RE = re.compile(
    r"\b(maybe|perhaps|might|sometimes|today|tonight|tomorrow|right now|just now|temporarily)\b"
    r"|(शायद|आज|कल|अभी|कभी-कभी)"
    r"|(ಬಹುಶಃ|ಇಂದು|ನಾಳೆ|ಈಗ|ಕೆಲವೊಮ್ಮೆ)",
    re.I,
)


def _detect_language_hint(text: str) -> str:
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn-IN"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi-IN"
    return "en-IN"


def _build_confirmation_prompt(key: str, value: str, lang: str) -> str:
    if key == "son_name":
        if lang == "kn-IN":
            return f"ನಿಮ್ಮ ಮಗನ ಹೆಸರು {value}, ಸರಿ ತಾನೇ?"
        if lang == "hi-IN":
            return f"क्या आपके बेटे का नाम {value} है?"
        return f"Is your son's name {value}?"
    if key == "son_work_location":
        if lang == "kn-IN":
            return f"ನಿಮ್ಮ ಮಗ {value} ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ, ಸರಿ ತಾನೇ?"
        if lang == "hi-IN":
            return f"क्या आपका बेटा {value} में काम करता है?"
        return f"Does your son work in {value}?"
    label = key.replace("_", " ")
    if lang == "kn-IN":
        return f"ನಾನು ಇದನ್ನು ನೆನಪಿಟ್ಟುಕೊಳ್ಳಲಾ: {label} — {value}?"
    if lang == "hi-IN":
        return f"क्या मैं यह याद रखूँ: {label} — {value}?"
    return f"Should I remember this: {label} is {value}?"


# Rules: (regex, category, key, base_confidence, always_confirm)
_EXTRACTION_RULES: list[tuple[re.Pattern[str], str, str, float, bool]] = [
    # --- A. Son and family identity (Kannada, Hindi, English) ---
    # Kannada: "ನನ್ನ ಮಗ ಅರವಿಂದ್ ಅಮೆರಿಕಾದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ."
    (
        re.compile(r"ನನ್ನ\s+ಮಗ\s+([^\s.,!?।]+)\s+([^\s.,!?।]+?)ದಲ್ಲಿ\s+ಕೆಲಸ\s+ಮಾಡುತ್ತಾನೆ"),
        "son_and_family",
        "son_name",
        0.92,
        False,
    ),
    (
        re.compile(r"ನನ್ನ\s+ಮಗ\s+[^\s.,!?।]+\s+([^\s.,!?।]+?)ದಲ್ಲಿ\s+ಕೆಲಸ\s+ಮಾಡುತ್ತಾನೆ"),
        "son_and_family",
        "son_work_location",
        0.88,
        False,
    ),
    (
        re.compile(r"ನನ್ನ\s+ಮಗನ\s+ಹೆಸರು\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)(?:[.,!?]|$)"),
        "son_and_family",
        "son_name",
        0.95,
        False,
    ),
    (
        re.compile(r"ನನ್ನ\s+ಮಗಳ\s+ಹೆಸರು\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)(?:[.,!?]|$)"),
        "people",
        "daughter_name",
        0.95,
        False,
    ),
    # Hindi: "मेरा बेटा अरविंद अमेरिका में काम करता है।"
    (
        re.compile(r"मेरा\s+बेटा\s+([^\s.,!?।]+)\s+([^\s.,!?।]+)\s+में\s+काम\s+करता\s+है"),
        "son_and_family",
        "son_name",
        0.92,
        False,
    ),
    (
        re.compile(r"मेरा\s+बेटा\s+[^\s.,!?।]+\s+([^\s.,!?।]+)\s+में\s+काम\s+करता\s+है"),
        "son_and_family",
        "son_work_location",
        0.88,
        False,
    ),
    (
        re.compile(r"मेरे\s+बेटे\s+का\s+नाम\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)\s+है"),
        "son_and_family",
        "son_name",
        0.95,
        False,
    ),
    (
        re.compile(r"मेरी\s+बेटी\s+का\s+नाम\s+([^\s.,!?।]+(?:\s+[^\s.,!?।]+)?)\s+है"),
        "people",
        "daughter_name",
        0.95,
        False,
    ),
    # English: son & family
    (
        re.compile(r"\bmy\s+son\s+([A-Za-z][A-Za-z'-]{1,30})\s+works\s+in\s+([A-Za-z][A-Za-z\s'-]{1,40}?)(?:[.,!?]|$)", re.I),
        "son_and_family",
        "son_name",
        0.92,
        False,
    ),
    (
        re.compile(r"\bmy\s+son(?:\s+[A-Za-z][A-Za-z'-]{1,30})?\s+works\s+in\s+([A-Za-z][A-Za-z\s'-]{1,40}?)(?:[.,!?]|$)", re.I),
        "son_and_family",
        "son_work_location",
        0.88,
        False,
    ),
    (
        re.compile(r"\bmy\s+son(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "son_and_family",
        "son_name",
        0.95,
        False,
    ),
    (
        re.compile(r"\bi\s+call\s+(?:my\s+son|him)\s+([A-Za-z][A-Za-z\s'-]{1,30}?)(?:[.,!?]|$)", re.I),
        "son_and_family",
        "son_preferred_address",
        0.9,
        False,
    ),
    (
        re.compile(r"\bmy\s+daughter(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "people",
        "daughter_name",
        0.95,
        False,
    ),
    (
        re.compile(r"\bmy\s+husband(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "people",
        "husband_name",
        0.95,
        False,
    ),
    (
        re.compile(r"\bmy\s+wife(?:'s|s)?\s+name\s+is\s+([A-Za-z][A-Za-z\s'-]{0,40}?)(?:[.,!?]|$)", re.I),
        "people",
        "wife_name",
        0.95,
        False,
    ),
    # --- B. Shared memories ---
    (
        re.compile(r"ನಾನು\s+ಮತ್ತು\s+ನನ್ನ\s+ಮಗ\s+([^\s.,!?।]+?)ಗೆ\s+ಪ್ರವಾಸಕ್ಕೆ\s+ಹೋಗಿದ್ದೆವು"),
        "shared_memories",
        "family_trip",
        0.9,
        False,
    ),
    (
        re.compile(r"\b(?:my\s+son\s+and\s+i|we)\s+(?:went|traveled|travelled)\s+to\s+([A-Za-z][A-Za-z\s'-]{1,50}?)(?:[.,!?]|$)", re.I),
        "shared_memories",
        "family_trip",
        0.9,
        False,
    ),
    (
        re.compile(r"\bwe\s+(?:always\s+)?celebrate\s+([A-Za-z][A-Za-z\s'-]{1,50}?)\s+together(?:[.,!?]|$)", re.I),
        "shared_memories",
        "family_celebration",
        0.88,
        False,
    ),
    # --- C. Communication preferences ---
    (
        re.compile(r"\bi\s+prefer\s+calling\s+in\s+the\s+(morning|afternoon|evening|night)(?:[.,!?]|$)", re.I),
        "communication_preferences",
        "preferred_call_time",
        0.9,
        False,
    ),
    (
        re.compile(r"\bi\s+(?:like|love|prefer)\s+hearing\s+(?:his\s+|my\s+son'?s?\s+)?(voice\s+messages?)(?:[.,!?]|$)", re.I),
        "communication_preferences",
        "prefers_voice_messages",
        0.9,
        False,
    ),
    # --- D. Emotional context ---
    (
        re.compile(r"\bi\s+(?:love|enjoy)\s+talking\s+about\s+([A-Za-z][A-Za-z\s'-]{2,60}?)(?:[.,!?]|$)", re.I),
        "emotional_context",
        "comforting_topic",
        0.85,
        False,
    ),
    (
        re.compile(r"\bi\s+miss\s+(?:him|my\s+son)\s+(?:most\s+)?during\s+([A-Za-z][A-Za-z\s'-]{2,50}?)(?:[.,!?]|$)", re.I),
        "emotional_context",
        "missing_occasion",
        0.85,
        False,
    ),
    # --- Existing Stage 3 routines & preferences ---
    (
        re.compile(
            r"\bi\s+usually\s+listen\s+to\s+([A-Za-z\s]{3,50}?)\s+in\s+the\s+morning(?:[.,!?]|$)",
            re.I,
        ),
        "routines",
        "morning_music_preference",
        0.88,
        False,
    ),
    (
        re.compile(
            r"\bi\s+usually\s+listen\s+to\s+([A-Za-z\s]{3,50}?)\s+in\s+the\s+evening(?:[.,!?]|$)",
            re.I,
        ),
        "routines",
        "evening_music_preference",
        0.88,
        False,
    ),
    (
        re.compile(
            r"\bmy\s+favou?rite\s+(?:bhajan|song|music)\s+is\s+([A-Za-z0-9\s'-]{2,60}?)(?:[.,!?]|$)",
            re.I,
        ),
        "preferences",
        "favourite_bhajan",
        0.9,
        False,
    ),
]

_LANGUAGE_PREF_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bi\s+prefer\s+(?:speaking\s+in\s+|talking\s+in\s+)?kannada\b", re.I), "kn-IN"),
    (re.compile(r"\bi\s+prefer\s+(?:speaking\s+in\s+|talking\s+in\s+)?hindi\b", re.I), "hi-IN"),
    (re.compile(r"\bi\s+prefer\s+(?:speaking\s+in\s+|talking\s+in\s+)?english\b", re.I), "en-IN"),
    (re.compile(r"(मुझे\s+हिंदी\s+पसंद\s+है|हिंदी\s+में\s+बात\s+करो)"), "hi-IN"),
    (re.compile(r"(ನನಗೆ\s+ಕನ್ನಡ\s+ಇಷ್ಟ|ಕನ್ನಡದಲ್ಲಿ\s+ಮಾತನಾಡಿ)"), "kn-IN"),
]


# Pronoun-based second-sentence employment patterns (only valid with an unambiguous son antecedent).
_PRONOUN_WORK_RULES: list[tuple[re.Pattern[str], str]] = [
    # Kannada: "ಅವನು ಅಮೆರಿಕಾದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ"
    (
        re.compile(r"(?:^|\s)ಅವನು\s+([^\s.,!?।]+?)ದಲ್ಲಿ\s+ಕೆಲಸ\s+ಮಾಡುತ್ತಾನೆ"),
        "kn-IN",
    ),
    # Hindi: "वह अमेरिका में काम करता है"
    (
        re.compile(r"(?:^|\s)वह\s+([^\s.,!?।]+)\s+में\s+काम\s+करता\s+है"),
        "hi-IN",
    ),
    # English: "He works in America"
    (
        re.compile(r"\bhe\s+works\s+in\s+([A-Za-z][A-Za-z\s'-]{1,40}?)(?:[.,!?]|$)", re.I),
        "en-IN",
    ),
]

# Competing male antecedents invalidate pronoun-to-son resolution.
_COMPETING_MALE_RE = re.compile(
    r"\b(husband|brother|father|uncle|friend|neighbour|neighbor)\b"
    r"|(पति|भाई|पिता|चाचा|दोस्त)"
    r"|(ಗಂಡ|ಅಣ್ಣ|ತಮ್ಮ|ತಂದೆ|ಸ್ನೇಹಿತ)",
    re.I,
)

# Clear son-antecedent marker inside a sentence.
_SON_MENTION_RE = re.compile(
    r"\bmy\s+son\b|(मेरा\s+बेटा|मेरे\s+बेटे)|(ನನ್ನ\s+ಮಗ|ನನ್ನ\s+ಮಗನ)",
    re.I,
)


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.!?।]+", text) if s.strip()]


def extract_memory_candidates(
    transcript: str,
    min_confidence: float = 0.75,
) -> list[ExtractedMemoryCandidate]:
    """Extract validated, non-sensitive relationship-aware memory candidates.

    Supports unambiguous pronoun resolution across sentences (e.g.,
    "ನನ್ನ ಮಗನ ಹೆಸರು ಅರವಿಂದ್. ಅವನು ಅಮೆರಿಕಾದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ.")
    without guessing when the male antecedent is missing or ambiguous.
    """
    text = transcript.strip()
    if not text:
        return []

    lang = _detect_language_hint(text)
    is_uncertain = bool(_UNCERTAIN_OR_TEMP_RE.search(text))
    candidates: list[ExtractedMemoryCandidate] = []
    seen_keys: set[tuple[str, str]] = set()

    for pattern, lang_code in _LANGUAGE_PREF_PATTERNS:
        if pattern.search(text):
            key_pair = ("preferences", "preferred_language")
            if key_pair not in seen_keys:
                seen_keys.add(key_pair)
                confidence = 0.6 if is_uncertain else 0.92
                needs_confirm = is_uncertain or confidence < min_confidence
                try:
                    candidates.append(
                        ExtractedMemoryCandidate(
                            category="preferences",
                            key="preferred_language",
                            value=lang_code,
                            confidence=confidence,
                            evidence_text=text[:500],
                            needs_confirmation=needs_confirm,
                            prompt_text=(
                                _build_confirmation_prompt("preferred_language", lang_code, lang)
                                if needs_confirm
                                else None
                            ),
                        )
                    )
                except ValidationError:
                    logger.warning("Skipped invalid extracted language preference candidate")

    for pattern, category, key, base_confidence, always_confirm in _EXTRACTION_RULES:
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
        needs_confirm = always_confirm or is_uncertain or confidence < min_confidence
        try:
            candidates.append(
                ExtractedMemoryCandidate(
                    category=category,  # type: ignore[arg-type]
                    key=key,
                    value=raw_value,
                    confidence=confidence,
                    evidence_text=text[:500],
                    needs_confirmation=needs_confirm,
                    prompt_text=(
                        _build_confirmation_prompt(key, raw_value, lang)
                        if needs_confirm
                        else None
                    ),
                )
            )
        except ValidationError:
            logger.warning("Skipped invalid extracted memory candidate (key=%s)", key)

    # Pronoun-based multi-sentence resolution for son_work_location.
    work_key_pair = ("son_and_family", "son_work_location")
    if work_key_pair not in seen_keys:
        sentences = _split_sentences(text)
        son_antecedent_clear = False
        for sentence in sentences:
            has_competing_male = bool(_COMPETING_MALE_RE.search(sentence))
            has_son_mention = bool(_SON_MENTION_RE.search(sentence))

            if has_competing_male:
                son_antecedent_clear = False
                continue

            if has_son_mention:
                son_antecedent_clear = True

            if not son_antecedent_clear:
                continue

            for p_pattern, _p_lang in _PRONOUN_WORK_RULES:
                pm = p_pattern.search(sentence)
                if not pm:
                    continue
                place = pm.group(1).strip()
                if not place or contains_sensitive_content("son_work_location", place):
                    continue
                seen_keys.add(work_key_pair)
                base_conf = 0.88
                confidence = min(base_conf, 0.55) if is_uncertain else base_conf
                needs_confirm = is_uncertain or confidence < min_confidence
                try:
                    candidates.append(
                        ExtractedMemoryCandidate(
                            category="son_and_family",
                            key="son_work_location",
                            value=place,
                            confidence=confidence,
                            evidence_text=sentence[:500],
                            needs_confirmation=needs_confirm,
                            prompt_text=(
                                _build_confirmation_prompt("son_work_location", place, lang)
                                if needs_confirm
                                else None
                            ),
                        )
                    )
                except ValidationError:
                    logger.warning("Skipped invalid pronoun-resolved work location candidate")
                break

    return candidates
