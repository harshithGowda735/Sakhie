"""Multilingual travel intent parser for Kannada, Hindi, and English.

Produces strictly validated action proposals — NEVER books rides automatically.
"""

from dataclasses import dataclass
import re

from app.schemas.travel import TravelIntentType

_CANCEL_RE = re.compile(
    r"(booking\s*cancel|ride\s*cancel|auto\s*cancel|ಕ್ಯಾನ್ಸಲ್\s*ಮಾಡು|ರದ್ದು\s*ಮಾಡು"
    r"|बुक(?:िंग)?\s*कैंसल|राइड\s*कैंसल"
    r"|\b(cancel\s+(my\s+)?(ride|auto|cab|booking))\b)",
    re.I,
)

_STATUS_RE = re.compile(
    r"(auto\s*ellide|ride\s*status|booking\s*status|ಆಟೋ\s*ಎಲ್ಲಿದೆ|ಸ್ಟೇಟಸ್"
    r"|ऑटो\s*कहाँ\s*है|बुकिंग\s*स्टेटस"
    r"|\b(where\s+is\s+my\s+(auto|cab|ride)|booking\s+status|check\s+(my\s+)?ride)\b)",
    re.I,
)

_BOOK_RE = re.compile(
    r"(auto\s*book\s*maadu|cab\s*book\s*maadu|book\s*maadu|ಆಟೋ\s*ಬುಕ್\s*ಮಾಡು|ಬುಕ್\s*ಮಾಡು"
    r"|ऑटो\s*बुक\s*करो|कैब\s*बुक\s*करो|बुक\s*करो|book\s*karo"
    r"|\b(book\s+(it|the\s+ride|an?\s+auto|a\s+cab|a\s+ride)|confirm\s+(the\s+)?booking)\b)",
    re.I,
)

_FARE_RE = re.compile(
    r"(eshtu\s*duddu|eshtu\s*aagutte|eshtu\s*agutte|ಎಷ್ಟು\s*ದುಡ್ಡು|ಎಷ್ಟು\s*ಆಗುತ್ತೆ|ಬೆಲೆ\s*ಎಷ್ಟು"
    r"|kitna\s*paisa|kitna\s*lagega|कितना\s*पैसा|कितना\s*लगेगा|किराया\s*कितना"
    r"|\b(how\s+much(\s+will\s+it\s+cost)?|what\s+is\s+the\s+fare|fare\s+estimate|estimated\s+fare)\b)",
    re.I,
)

_TIME_RE = re.compile(
    r"(eshtu\s*hottu|ಎಷ್ಟು\s*ಹೊತ್ತು|kitna\s*time|कितना\s*समय"
    r"|\b(how\s+long(\s+will\s+it\s+take)?|travel\s+time|duration)\b)",
    re.I,
)

_AUTO_FIND_RE = re.compile(
    r"(auto\s*huduku|auto\s*sigutta|ಆಟೋ\s*ಹುಡುಕು|ಆಟೋ\s*ಸಿಗುತ್ತಾ|auto\s*dhoondo|ऑटो\s*ढूँढो|ऑटो\s*चाहिए"
    r"|\b(find\s+(an?\s+)?auto|need\s+(an?\s+)?auto|get\s+(an?\s+)?auto)\b)",
    re.I,
)

_CAB_FIND_RE = re.compile(
    r"(cab\s*huduku|taxi\s*huduku|ಕ್ಯಾಬ್\s*ಹುಡುಕು|कैब\s*ढूँढो|टैक्सी\s*चाहिए"
    r"|\b(find\s+(a\s+)?(cab|taxi)|need\s+(a\s+)?(cab|taxi))\b)",
    re.I,
)

_RIDE_FIND_RE = re.compile(
    r"(ge\s+hogbeku|ಗೆ\s+ಹೋಗಬೇಕು|jaana\s+hai|जाना\s+है"
    r"|\b(find\s+(a\s+)?ride|want\s+to\s+(go|visit)\s+(to\s+)?)\b)",
    re.I,
)

_AMBIGUOUS_DESTINATIONS = {"temple", "mandir", "hospital", "market", "station", "devasthana", "ದೇವಸ್ಥಾನ"}


@dataclass(frozen=True)
class DetectedTravelIntent:
    intent: TravelIntentType
    vehicle_category: str | None
    destination: str | None
    is_ambiguous_destination: bool
    source_utterance: str


def _extract_destination(text: str) -> str | None:
    patterns = [
        re.compile(r"\b(?:to|visit)\s+(?:the\s+)?([a-zA-Z0-9\s]{2,60}?)(?:\.|,|\?|$)", re.I),
        re.compile(r"([a-zA-Z\s]{2,40}?)\s+ge\s+hogbeku", re.I),
        re.compile(r"([a-zA-Z\s]{2,40}?)\s+jaana\s+hai", re.I),
        re.compile(r"(?:auto|cab|ride)\s+to\s+(?:the\s+)?([a-zA-Z0-9\s]{2,60}?)(?:\.|,|\?|$)", re.I),
    ]
    for pat in patterns:
        m = pat.search(text)
        if m:
            cand = m.group(1).strip(" .,!?\"'")
            cand = re.sub(r"^(sakhie|nanage|mujhe|find|me|an?|the)\s+", "", cand, flags=re.I).strip()
            if len(cand) >= 2:
                return cand
    return None


def detect_travel_intent(transcript: str) -> DetectedTravelIntent | None:
    text = transcript.strip()
    if not text:
        return None

    if _CANCEL_RE.search(text):
        return DetectedTravelIntent("CANCEL_RIDE", None, None, False, text)
    if _STATUS_RE.search(text):
        return DetectedTravelIntent("CHECK_BOOKING_STATUS", None, None, False, text)
    if _BOOK_RE.search(text):
        veh = "cab" if "cab" in text.lower() or "कैब" in text else "auto"
        return DetectedTravelIntent("BOOK_RIDE", veh, _extract_destination(text), False, text)
    if _FARE_RE.search(text):
        return DetectedTravelIntent("GET_FARE_ESTIMATE", None, _extract_destination(text), False, text)
    if _TIME_RE.search(text):
        return DetectedTravelIntent("GET_TRAVEL_TIME", None, _extract_destination(text), False, text)

    is_auto = bool(_AUTO_FIND_RE.search(text))
    is_cab = bool(_CAB_FIND_RE.search(text))
    is_ride = bool(_RIDE_FIND_RE.search(text))
    if not (is_auto or is_cab or is_ride):
        return None

    dest = _extract_destination(text)
    ambiguous = bool(dest and dest.lower().strip() in _AMBIGUOUS_DESTINATIONS)
    intent: TravelIntentType = "FIND_AUTO" if is_auto else ("FIND_CAB" if is_cab else "FIND_RIDE")
    veh = "auto" if is_auto else ("cab" if is_cab else "auto")
    return DetectedTravelIntent(intent, veh, dest, ambiguous, text)


def build_travel_reply(intent: DetectedTravelIntent, language_code: str) -> str:
    if intent.intent == "CANCEL_RIDE":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ನಿಮ್ಮ ಬುಕಿಂಗ್ ರದ್ದು ಮಾಡಲು ವಿನಂತಿ ಕಳಿಸುತ್ತಿದ್ದೇನೆ."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, मैं आपकी बुकिंग रद्द करने का अनुरोध कर रही हूँ।"
        return "Okay Amma, I am requesting to cancel your ride now."

    if intent.intent == "BOOK_RIDE":
        if language_code == "kn-IN":
            return "ಅಮ್ಮಾ, ಬುಕ್ ಮಾಡುವ ಮೊದಲು ದಯವಿಟ್ಟು ಪಿಕಪ್, ಗಮ್ಯಸ್ಥಾನ ಮತ್ತು ದರವನ್ನು ದೃಢೀಕರಿಸಿ."
        if language_code == "hi-IN":
            return "अम्मा, बुक करने से पहले कृपया पिकअप, जगह और किराया पुष्टि करें।"
        return "Before booking, please confirm your pickup location, destination, and fare, Amma."

    if intent.intent == "GET_FARE_ESTIMATE":
        if language_code == "kn-IN":
            return "ಅಮ್ಮಾ, ನಾನು ದರವನ್ನು ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ. ದಯವಿಟ್ಟು ಗಮ್ಯಸ್ಥಾನವನ್ನು ಹೇಳಿ."
        if language_code == "hi-IN":
            return "अम्मा, मैं किराया जाँच रही हूँ। कृपया जगह का नाम बताइए।"
        return "I can check an estimated fare for you, Amma. Please confirm your pickup and destination."

    if intent.is_ambiguous_destination or not intent.destination:
        if language_code == "kn-IN":
            return "ಖಂಡಿತ ಅಮ್ಮಾ. ಯಾವ ಸ್ಥಳಕ್ಕೆ ಹೋಗಬೇಕು ಎಂದು ಪೂರ್ತಿ ಹೆಸರು ಹೇಳುತ್ತೀರಾ?"
        if language_code == "hi-IN":
            return "ज़रूर अम्मा। आप किस जगह जाना चाहती हैं? पूरा नाम बताइए।"
        return "Sure Amma. Which exact place would you like to visit?"

    if language_code == "kn-IN":
        return f"ಖಂಡಿತ ಅಮ್ಮಾ. {intent.destination} ಗೆ ಪ್ರಯಾಣದ ಆಯ್ಕೆಗಳನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇನೆ. ನಿಮ್ಮ ಈಗಿನ ಸ್ಥಳವನ್ನು ಪಿಕಪ್ ಆಗಿ ಬಳಸಲಾ?"
    if language_code == "hi-IN":
        return f"ज़रूर अम्मा। मैं {intent.destination} के लिए सवारी ढूँढ रही हूँ। क्या आपकी मौजूदा जगह पिकअप रखूँ?"
    return f"Sure Amma. I am checking travel options to {intent.destination}. Should I use your current location as the pickup point?"
