"""Deterministic multilingual payment-request detector and safety replies.

CRITICAL SAFETY RULE:
Sakhie must NEVER automatically execute financial transactions from voice
instructions. Any detected payment request is recorded strictly as
``pending_review`` for human review by the linked family member.
"""

from dataclasses import dataclass
import re

_PAYMENT_REQUEST_RE = re.compile(
    # English
    r"\b("
    r"pay\s+(?:my|the|this|our)?\s*(?:[a-z]+\s+)?bills?"
    r"|pay\s+(?:for|to|rs\.?|inr|rupees?|\u20b9)"
    r"|transfer\s+(?:money|funds|rs\.?|inr|\u20b9)"
    r"|send\s+(?:money|payment|rs\.?|inr|\u20b9)"
    r"|make\s+(?:a\s+)?(?:upi\s+)?payment"
    r"|upi\s+pay"
    r"|recharge\s+(?:my|the)\s+(?:phone|mobile|tv|dth)"
    r")\b"
    # Hindi
    r"|(बिल\s*(?:भर|पे|जमा)\s*(?:दो|करो|कर\s*दो|कीजिए)"
    r"|पैसे\s*(?:भेज|ट्रांसफर)\s*(?:दो|करो|कर\s*दो)"
    r"|पेमेंट\s*(?:कर|भेज)\s*(?:दो|करो|कर\s*दो)"
    r"|रिचार्ज\s*कर\s*(?:दो|दीजिए))"
    # Kannada
    r"|(ಬಿಲ್\s*(?:ಕಟ್ಟು|ಕಟ್ಟಿ|ಪೇ\s*ಮಾಡು|ಪೇ\s*ಮಾಡಿ)"
    r"|ಹಣ\s*(?:ಕಳಿಸು|ಕಳಿಸಿ|ಟ್ರಾನ್ಸ್\s*ಫರ್\s*ಮಾಡು|ಪಾವತಿಸು)"
    r"|ಪೇಮೆಂಟ್\s*(?:ಮಾಡು|ಮಾಡಿ)"
    r"|ರೀಚಾರ್ಜ್\s*(?:ಮಾಡು|ಮಾಡಿ))",
    re.I,
)

_AMOUNT_RE = re.compile(
    r"(?:\u20b9|rs\.?|inr|rupees?)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)"
    r"|([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(?:rupees?|rs\.?|रुपये|ರुपಾಯಿ|ರೂಪಾಯಿ)",
    re.I,
)

_PAYEE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(electricity|power|light|बिजली|ಕರೆಂಟ್|ವಿದ್ಯುತ್)", re.I), "Electricity bill"),
    (re.compile(r"(water|पानी|ನೀರು|ನೀರಿನ)", re.I), "Water bill"),
    (re.compile(r"(gas|cylinder|गैस|ಗ್ಯಾಸ್)", re.I), "Gas bill"),
    (re.compile(r"(phone|mobile|recharge|फोन|मोबाइल|रिचार्ज|ಫೋನ್|ಮೊಬೈಲ್|ರೀಚಾರ್ಜ್)", re.I), "Phone recharge"),
    (re.compile(r"(internet|wifi|broadband|इंटरनेट|ಇಂಟರ್ನೆಟ್)", re.I), "Internet bill"),
    (re.compile(r"(rent|किराया|ಬಾಡಿಗೆ)", re.I), "Rent payment"),
    (re.compile(r"(medicine|pharmacy|दवाई|ಔಷಧಿ)", re.I), "Medicine payment"),
]


@dataclass(frozen=True)
class DetectedPaymentRequest:
    """Structured metadata extracted from a payment-related voice instruction."""

    payee_or_description: str
    amount_text: str | None
    source_utterance: str


def detect_payment_request(transcript: str) -> DetectedPaymentRequest | None:
    """Detect whether the user asked to pay a bill or transfer money."""
    text = transcript.strip()
    if not text:
        return None
    if not _PAYMENT_REQUEST_RE.search(text):
        return None

    description = "Payment request"
    for pattern, label in _PAYEE_PATTERNS:
        if pattern.search(text):
            description = label
            break
    else:
        description = text[:120]

    amount_text: str | None = None
    amount_match = _AMOUNT_RE.search(text)
    if amount_match:
        raw_num = amount_match.group(1) or amount_match.group(2)
        if raw_num:
            amount_text = f"₹{raw_num}"

    return DetectedPaymentRequest(
        payee_or_description=description,
        amount_text=amount_text,
        source_utterance=text,
    )


def build_payment_safety_reply(
    payee_or_description: str,
    language_code: str,
) -> str:
    """Return a warm, firm refusal explaining that Sakhie cannot execute payments."""
    if language_code == "kn-IN":
        return (
            "ಅಮ್ಮಾ, ನಾನು ನೇರವಾಗಿ ಬಿಲ್ ಕಟ್ಟಲು ಅಥವಾ ಹಣ ಕಳಿಸಲು ಆಗುವುದಿಲ್ಲ. "
            "ನಿಮ್ಮ ಸುರಕ್ಷತೆಗಾಗಿ ಈ ವಿನಂತಿಯನ್ನು ನಿಮ್ಮ ಮಗನ ಪರಿಶೀಲನೆಗೆ ದಾಖಲಿಸಿದ್ದೇನೆ. "
            "ಯಾವುದೇ ಹಣ ಕಡಿತವಾಗಿಲ್ಲ."
        )
    if language_code == "hi-IN":
        return (
            "अम्मा, मैं सीधे बिल का भुगतान नहीं कर सकती और न ही पैसे भेज सकती हूँ। "
            "आपकी सुरक्षा के लिए मैंने यह अनुरोध आपके बेटे के देखने के लिए दर्ज कर दिया है। "
            "कोई भुगतान नहीं किया गया है।"
        )
    return (
        f"I cannot pay bills or transfer money automatically. "
        f"For your safety, I have recorded your request for {payee_or_description} "
        f"so your son can review it. No payment has been made."
    )
