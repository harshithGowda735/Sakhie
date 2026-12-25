"""Spoken yes/no confirmation classifier and multilingual response helpers."""

import re
from typing import Literal

ConfirmationDecision = Literal["confirm", "reject", "ambiguous"]

_AFFIRMATIVE_RE = re.compile(
    r"^\s*("
    r"ಹೌದು|ಹೌದು\s+ಸರಿ|ಸರಿ|ಹೂಂ|ಖಂಡಿತ|ನಿಜ"
    r"|हाँ|हां|जी\s+हाँ|जी\s+हां|जी|सही\s+है|बिल्कुल|ठीक\s+है"
    r"|yes|yeah|yep|yup|correct|right|that's\s+right|thats\s+right|sure|ok|okay"
    r")\s*[.!?।]*\s*$",
    re.I,
)

_NEGATIVE_RE = re.compile(
    r"^\s*("
    r"ಇಲ್ಲ|ಬೇಡ|ತಪ್ಪು|ಅಲ್ಲ|ಸರಿಯಲ್ಲ|ನೆನಪಿಟ್ಟುಕೊಳ್ಳಬೇಡ"
    r"|नहीं|नही|जी\s+नहीं|गलत\s+है|मत\s+याद\s+रखना|ना"
    r"|no|nope|nah|wrong|incorrect|not\s+right|don't\s+save|dont\s+save"
    r")\s*[.!?।]*\s*$",
    re.I,
)


def classify_confirmation_reply(transcript: str) -> ConfirmationDecision:
    """Classify a short spoken reply as affirmative, negative, or ambiguous."""
    cleaned = transcript.strip()
    if not cleaned:
        return "ambiguous"
    if _AFFIRMATIVE_RE.match(cleaned):
        return "confirm"
    if _NEGATIVE_RE.match(cleaned):
        return "reject"
    return "ambiguous"


def confirmation_saved_reply(value: str, language_code: str) -> str:
    if language_code == "kn-IN":
        return f"ಧನ್ಯವಾದಗಳು, ನಾನು '{value}' ಎಂದು ನೆನಪಿಟ್ಟುಕೊಂಡಿದ್ದೇನೆ."
    if language_code == "hi-IN":
        return f"धन्यवाद, मैंने '{value}' याद रख लिया है।"
    return f"Thank you, I have remembered '{value}'."


def confirmation_rejected_reply(value: str, language_code: str) -> str:
    if language_code == "kn-IN":
        return f"ಸರಿ, ನಾನು '{value}' ಅನ್ನು ನೆನಪಿಟ್ಟುಕೊಳ್ಳುವುದಿಲ್ಲ."
    if language_code == "hi-IN":
        return f"ठीक है, मैं '{value}' याद नहीं रखूँगी।"
    return f"Okay, I will not save '{value}'."


def confirmation_clarify_reply(prompt_text: str | None, language_code: str) -> str:
    fallback = prompt_text or ""
    if language_code == "kn-IN":
        return f"ದಯವಿಟ್ಟು ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಹೇಳುತ್ತೀರಾ? {fallback}".strip()
    if language_code == "hi-IN":
        return f"कृपया हाँ या नहीं में बताइए। {fallback}".strip()
    return f"Could you please say yes or no? {fallback}".strip()
