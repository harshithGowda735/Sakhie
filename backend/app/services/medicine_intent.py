"""Multilingual medicine reminder intent parser (Kannada, Hindi, English).

STRICT SAFETY: Never prescribes medicine, never infers dosage, and never invents
a missing reminder time (e.g. "after breakfast" without a time asks the user).
"""

from dataclasses import dataclass
import re

_TAKEN_RE = re.compile(
    r"(medicine\s*tagondiddene|maatre\s*tagondiddene|ಮಾತ್ರೆ\s*ತೆಗೆದುಕೊಂಡೆ|ಔಷಧಿ\s*ತೆಗೆದುಕೊಂಡೆ"
    r"|dawa\s*le\s*li|maine\s+dawa\s+le\s+li|दवा\s*ले\s*ली|दवाई\s*ले\s*ली"
    r"|\b(i\s+(have\s+)?taken\s+(my\s+)?(medicine|pill|tablet|it)|taken\s+my\s+medicine|took\s+it)\b)",
    re.I,
)

_SNOOZE_RE = re.compile(
    r"(nimisha\s*aadmele|ನಿಮಿಷ\s*ಆದಮೇಲೆ|minute\s*baad|मिनट\s*बाद"
    r"|\b(remind\s+(me\s+)?(again\s+)?(after|in)\s+\d+\s*min|snooze)\b)",
    re.I,
)

_PAUSE_RE = re.compile(
    r"(reminder\s*na?\s*nillisu|reminder\s*ko?\s*band|ರಿಮೈಂಡರ್\s*ನಿಲ್ಲಿಸು|रिमाइंडर\s*बंद"
    r"|\b(pause|stop)\s+(this|my|the)?\s*.*reminder\b)",
    re.I,
)

_LIST_RE = re.compile(
    r"(\b(list|show|what\s+are)\s+(my\s+)?(medicine\s+)?reminders?\b)",
    re.I,
)

_CREATE_RE = re.compile(
    r"(medicine\s*nenapisu|medicine\s*reminder|ಮಾತ್ರೆ\s*ನೆನಪಿಸು|ಔಷಧಿ\s*ನೆನಪಿಸು"
    r"|dawa\s*yaad\s*dilana|dawa\s*ki\s*yaad|दवा\s*याद\s*दिलाना|दवाई\s*याद\s*दिलाना"
    r"|\b(remind\s+me\s+.*(medicine|pill|tablet|every\s+morning|every\s+night|every\s+day))\b)",
    re.I,
)

_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|gante|baje|बजे|ಗಂಟೆ)?\b", re.I)
_MINUTES_RE = re.compile(r"\b(\d{1,3})\s*(?:min(?:ute)?s?|nimisha|ನಿಮಿಷ|मिनट)\b", re.I)


@dataclass(frozen=True)
class DetectedMedicineIntent:
    intent: str
    scheduled_time_hhmm: str | None
    snooze_minutes: int | None
    needs_time_clarification: bool
    source_utterance: str


def _parse_hhmm(text: str) -> str | None:
    lower = text.lower()
    for m in _TIME_RE.finditer(text):
        hour = int(m.group(1))
        minute = int(m.group(2) or "0")
        mer = (m.group(3) or "").lower()
        if hour > 23 or minute > 59:
            continue
        if mer == "pm" and hour < 12:
            hour += 12
        elif mer == "am" and hour == 12:
            hour = 0
        elif mer not in ("am", "pm") and ("night" in lower or "raat" in lower or "ratri" in lower or "ರಾತ್ರಿ" in text or "रात" in text):
            if 1 <= hour <= 11:
                hour += 12
        if mer or m.group(2) is not None or ("at " in lower):
            return f"{hour:02d}:{minute:02d}"
    return None


def detect_medicine_intent(transcript: str) -> DetectedMedicineIntent | None:
    text = transcript.strip()
    if not text:
        return None

    if _TAKEN_RE.search(text):
        return DetectedMedicineIntent("MARK_MEDICINE_TAKEN", None, None, False, text)
    if _SNOOZE_RE.search(text):
        mm = _MINUTES_RE.search(text)
        mins = int(mm.group(1)) if mm else 15
        return DetectedMedicineIntent("SNOOZE_MEDICINE_REMINDER", None, max(5, min(mins, 120)), False, text)
    if _PAUSE_RE.search(text):
        return DetectedMedicineIntent("PAUSE_MEDICINE_REMINDER", None, None, False, text)
    if _LIST_RE.search(text):
        return DetectedMedicineIntent("LIST_MEDICINE_REMINDERS", None, None, False, text)
    if _CREATE_RE.search(text):
        hhmm = _parse_hhmm(text)
        return DetectedMedicineIntent(
            "CREATE_MEDICINE_REMINDER",
            hhmm,
            None,
            needs_time_clarification=(hhmm is None),
            source_utterance=text,
        )
    return None


def build_medicine_reply(intent: DetectedMedicineIntent, language_code: str) -> str:
    if intent.intent == "MARK_MEDICINE_TAKEN":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ನೀವು ಮಾತ್ರೆ ತೆಗೆದುಕೊಂಡಿದ್ದೀರಿ ಎಂದು ದಾಖಲಿಸುತ್ತಿದ್ದೇನೆ. ಕಾಳಜಿ ವಹಿಸಿ."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, मैंने दर्ज कर लिया कि आपने दवा ले ली है। अपना ध्यान रखें।"
        return "Okay Amma. I've noted that you confirmed taking your reminder. Take care."

    if intent.intent == "SNOOZE_MEDICINE_REMINDER":
        mins = intent.snooze_minutes or 15
        if language_code == "kn-IN":
            return f"ಖಂಡಿತ ಅಮ್ಮಾ, ಇನ್ನು {mins} ನಿಮಿಷ ಆದಮೇಲೆ ಮತ್ತೆ ನೆನಪಿಸುತ್ತೇನೆ."
        if language_code == "hi-IN":
            return f"ज़रूर अम्मा, मैं {mins} मिनट बाद फिर याद दिला दूँगी।"
        return f"Sure Amma. I'll remind you again in {mins} minutes."

    if intent.intent == "PAUSE_MEDICINE_REMINDER":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ಈ ರಿಮೈಂಡರ್ ಅನ್ನು ನಿಲ್ಲಿಸಲು ನಿಮ್ಮ ದೃಢೀಕರಣ ಬೇಕು."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, कृपया पुष्टि करें कि आप इस रिमाइंडर को रोकना चाहती हैं।"
        return "Okay Amma. Please confirm which reminder you'd like me to pause."

    if intent.needs_time_clarification:
        if language_code == "kn-IN":
            return "ಖಂಡಿತ ಅಮ್ಮಾ. ಎಷ್ಟು ಗಂಟೆಗೆ ನೆನಪಿಸಬೇಕು ಎಂದು ಹೇಳುತ್ತೀರಾ?"
        if language_code == "hi-IN":
            return "ज़रूर अम्मा। मैं आपको किस समय याद दिलाऊँ?"
        return "Sure Amma. What exact time should I remind you?"

    if language_code == "kn-IN":
        return f"ಸರಿ ಅಮ್ಮಾ. ಪ್ರತಿದಿನ {intent.scheduled_time_hhmm} ಕ್ಕೆ ನೆನಪಿಸಲು ಉಳಿಸಿಕೊಳ್ಳಲಾ?"
    if language_code == "hi-IN":
        return f"ठीक है अम्मा। क्या मैं रोज़ {intent.scheduled_time_hhmm} का रिमाइंडर सेव कर दूँ?"
    return f"Okay Amma. Should I save a reminder for {intent.scheduled_time_hhmm}?"
