"""Deterministic Mock Mode voice service for testing without Sarvam credentials."""

from sqlalchemy.orm import Session

from app.db.models import ConversationEvent, ConversationSession
from app.schemas.voice import SupportedLanguage, VoiceTurnRequest, VoiceTurnResponse

_MOCK_GREETINGS: dict[SupportedLanguage, str] = {
    "hi-IN": "Namaste, main Sakhie hoon. Yeh mock mode pratikriya hai.",
    "kn-IN": "Namaskara, naanu Sakhie. Idu mock mode prathikriye.",
    "en-IN": "Hello, I am Sakhie. This is a deterministic mock mode response.",
}

MOCK_NOTICE = (
    "Mock mode active: predictable test response returned without calling "
    "Sarvam AI or executing real AI processing."
)


def process_mock_voice_turn(
    payload: VoiceTurnRequest,
    db: Session,
) -> VoiceTurnResponse:
    """Create a predictable mock response and record the turn in the database."""
    session = None
    if payload.session_id:
        session = db.get(ConversationSession, payload.session_id)

    if session is None:
        session = ConversationSession(
            id=payload.session_id if payload.session_id else None,
            language_code=payload.language_code,
            is_mock=True,
        )
        db.add(session)
        db.flush()

    greeting = _MOCK_GREETINGS[payload.language_code]
    reply_text = f"{greeting} Received: {payload.transcript.strip()}"

    db.add(
        ConversationEvent(
            session_id=session.id,
            event_type="mock_turn",
            summary_text=f"Mock turn ({payload.language_code}): {payload.transcript.strip()}",
            language_code=payload.language_code,
            is_mock=True,
        )
    )
    db.commit()

    return VoiceTurnResponse(
        session_id=session.id,
        language_code=payload.language_code,
        transcript=payload.transcript.strip(),
        reply_text=reply_text,
        is_mock=True,
        provider="mock",
        notice=MOCK_NOTICE,
    )
