"""Multilingual emergency & help intent parser with strict false-positive guards.

Explicitly ignores negated phrases like:
- "Don't call anyone."
- "I don't need help."
- "I was just asking."
"""

from dataclasses import dataclass
import re

from app.schemas.safety import HelpIntentType

_NEGATION_RE = re.compile(
    r"(don'?t\s+call|do\s+not\s+call|don'?t\s+need\s+help|no\s+help\s+needed"
    r"|just\s+asking|not\s+an\s+emergency|call\s+beda|sahaya\s+beda|call\s+mat\s+karo|madad\s+nahi)",
    re.I,
)

_CANCEL_RE = re.compile(
    r"(cancel\s+(help|emergency|call)|stop\s+calling|ನಿಲ್ಲಿಸು|कैंसल\s*करो)",
    re.I,
)

_EMERGENCY_RE = re.compile(
    r"(\bemergency\b|not\s+feeling\s+safe|need\s+urgent\s+help"
    r"|emergency\s+ide|ತುರ್ತು|ಅಪಾಯ|emergency\s+hai|इमरजेंसी|बचाओ)",
    re.I,
)

_CALL_SON_RE = re.compile(
    r"(nanna\s+maganige\s+call|maganige\s+call|ಮಗನಿಗೆ\s+ಕಾಲ್|ಮಗನಿಗೆ\s+ಫೋನ್"
    r"|mere\s+bete\s+ko\s+(phone|call)|bete\s+ko\s+call|बेटे\s*को\s*(फोन|कॉल)"
    r"|\b(call\s+my\s+son|phone\s+my\s+son|ring\s+my\s+son)\b)",
    re.I,
)

_HELP_RE = re.compile(
    r"(nanage\s+sahaya\s+beku|sahaya\s+beku|ಸಹಾಯ\s+ಬೇಕು"
    r"|mujhe\s+madad\s+chahiye|madad\s+chahiye|मदद\s*चाहिए"
    r"|\b(i\s+need\s+help|please\s+help|contact\s+my\s+family)\b"
    r"|\bhelp\s+me\b(?!\s+(call|play|find|book|check|remind|open|send|read|write|set|make|get|search)))",
    re.I,
)


@dataclass(frozen=True)
class DetectedSafetyIntent:
    intent: HelpIntentType
    is_urgent: bool
    source_utterance: str


def detect_safety_intent(transcript: str) -> DetectedSafetyIntent | None:
    text = transcript.strip()
    if not text:
        return None

    # False-positive protection: negated phrases NEVER trigger help/emergency flows.
    if _NEGATION_RE.search(text):
        return None

    if _CANCEL_RE.search(text):
        return DetectedSafetyIntent("CANCEL_HELP_REQUEST", False, text)
    if _EMERGENCY_RE.search(text):
        return DetectedSafetyIntent("EMERGENCY_REQUEST", True, text)
    if _CALL_SON_RE.search(text):
        return DetectedSafetyIntent("CALL_SON", False, text)
    if _HELP_RE.search(text):
        return DetectedSafetyIntent("REQUEST_HELP", False, text)
    return None


def build_safety_reply(intent: DetectedSafetyIntent, language_code: str) -> str:
    if intent.intent == "EMERGENCY_REQUEST":
        if language_code == "kn-IN":
            return "ಅಮ್ಮಾ, ಈಗಲೇ ಸಹಾಯದ ಬಟನ್ ತೆರೆಯುತ್ತಿದ್ದೇನೆ. ದಯವಿಟ್ಟು ಕರೆ ಮಾಡಲು ಒತ್ತಿ."
        if language_code == "hi-IN":
            return "अम्मा, मैं तुरंत मदद का विकल्प खोल रही हूँ। कृपया कॉल करने के लिए दबाएँ।"
        return "Amma, I'm opening the emergency call option right now. Tap to call your trusted contact."
    if intent.intent == "CALL_SON":
        if language_code == "kn-IN":
            return "ಅಮ್ಮಾ, ನಿಮ್ಮ ಮಗನಿಗೆ ಈಗ ಕಾಲ್ ಮಾಡಲಾ?"
        if language_code == "hi-IN":
            return "अम्मा, क्या मैं अभी आपके बेटे को फोन लगाऊँ?"
        return "Shall I open the dialer to call your son now, Amma?"
    if intent.intent == "REQUEST_HELP":
        if language_code == "kn-IN":
            return "ಅಮ್ಮಾ, ನಾನು ಇಲ್ಲಿದ್ದೇನೆ. ನಿಮ್ಮ ಕುಟುಂಬಕ್ಕೆ ಕಾಲ್ ಮಾಡಲಾ?"
        if language_code == "hi-IN":
            return "अम्मा, मैं यहीं हूँ। क्या मैं आपके परिवार को कॉल करूँ?"
        return "I'm here with you, Amma. Would you like me to help you call your family?"
    return "Okay Amma, I have cancelled the help request."
