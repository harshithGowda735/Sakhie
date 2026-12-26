"""Multilingual detector and natural responses for checking/playing son's voice messages."""

import re

_MESSAGE_CHECK_RE = re.compile(
    # Kannada
    r"(ಸಂದೇಶ\s+ಕಳುಹಿಸಿದ್ದಾನಾ|ಧ್ವನಿ\s+ಸಂದೇಶ\s+ಕೇಳಿಸು|ಏನಾದರೂ\s+ಹೇಳಿದ್ದಾನಾ|ಸಂದೇಶ\s+ಬಂದಿದೆಯಾ|ವಾಯ್ಸ್\s+ಮೆಸೇಜ್)"
    # Hindi
    r"|(संदेश\s+भेजा\s+है|वॉइस\s+मैसेज\s+सुनाओ|कोई\s+मैसेज\s+आया\s+है|बेटे\s+का\s+मैसेज)"
    # English
    r"|\b(sent\s+me\s+a\s+message|any\s+messages?\s+from\s+my\s+son|play\s+my\s+son'?s?\s+voice\s+message|check\s+.*messages?)\b",
    re.I,
)


def is_family_message_request(transcript: str, known_son_name: str | None = None) -> bool:
    """Return True if the mother is genuinely asking to check or play a family voice message."""
    text = transcript.strip()
    if not text:
        return False
    if _MESSAGE_CHECK_RE.search(text):
        return True
    if known_son_name and known_son_name in text:
        if re.search(r"(ಸಂದೇಶ|ಹೇಳಿದ್ದಾನಾ|ಮೆಸೇಜ್|संदेश|मैसेज|message)", text, re.I):
            return True
    return False


def build_message_available_reply(
    sender_name: str | None,
    unread_count: int,
    language_code: str,
) -> str:
    """Build a warm, transparent announcement introducing the son's genuine recording."""
    name = sender_name or (
        "ನಿಮ್ಮ ಮಗ" if language_code == "kn-IN" else ("आपके बेटे" if language_code == "hi-IN" else "your son")
    )
    if language_code == "kn-IN":
        if unread_count == 1:
            return f"ಅಮ್ಮಾ, {name} ನಿಮಗೆ ಒಂದು ಧ್ವನಿ ಸಂದೇಶ ಕಳುಹಿಸಿದ್ದಾರೆ. ಕೇಳಿಸುತ್ತೇನೆ."
        return f"ಅಮ್ಮಾ, {name} ನಿಮಗೆ {unread_count} ಧ್ವನಿ ಸಂದೇಶಗಳನ್ನು ಕಳುಹಿಸಿದ್ದಾರೆ. ಹೊಸದನ್ನು ಕೇಳಿಸುತ್ತೇನೆ."
    if language_code == "hi-IN":
        if unread_count == 1:
            return f"अम्मा, {name} ने आपके लिए एक वॉइस मैसेज भेजा है। मैं अभी सुनाती हूँ।"
        return f"अम्मा, {name} ने आपके लिए {unread_count} वॉइस मैसेज भेजे हैं। मैं नया वाला सुनाती हूँ।"
    if unread_count == 1:
        return f"You have a voice message from {name}. I will play the original recording for you."
    return f"You have {unread_count} unread voice messages from {name}. I will play the newest recording for you."


def build_no_message_reply(language_code: str) -> str:
    """Build an honest response when no unread family voice messages exist."""
    if language_code == "kn-IN":
        return "ಅಮ್ಮಾ, ಈಗ ನಿಮ್ಮ ಮಗನಿಂದ ಯಾವುದೇ ಹೊಸ ಧ್ವನಿ ಸಂದೇಶ ಬಂದಿಲ್ಲ."
    if language_code == "hi-IN":
        return "अम्मा, अभी आपके बेटे की तरफ से कोई नया वॉइस मैसेज नहीं आया है।"
    return "You do not have any new voice messages from your son right now."
