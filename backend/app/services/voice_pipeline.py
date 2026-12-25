"""End-to-end voice turn orchestration pipeline (Sarvam AI + Mock Mode)."""

import base64
import io
import wave
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.models import ConversationEvent, ConversationSession
from app.providers.sarvam_chat import SarvamChatProvider
from app.providers.sarvam_http import SarvamHttpClient
from app.providers.sarvam_stt import SarvamSTTProvider
from app.providers.sarvam_tts import SarvamTTSProvider
from app.schemas.voice import (
    ProviderStepMetadata,
    SupportedLanguage,
    VoiceAudioTurnResponse,
    VoicePipelineMetadata,
)
from app.services.audio_validation import ValidatedAudio

logger = get_logger("sakhie.voice.pipeline")

_MOCK_AUDIO_REPLIES: dict[SupportedLanguage, str] = {
    "hi-IN": "Namaste, main Sakhie hoon. Yeh mock mode audio response hai.",
    "kn-IN": "Namaskara, naanu Sakhie. Idu mock mode audio prathikriye.",
    "en-IN": "Hello, I am Sakhie. This is a mock mode audio response.",
}

_MAX_HISTORY_EVENTS = 6


def _build_silent_wav_base64(duration_ms: int = 100, sample_rate: int = 16000) -> str:
    """Create a tiny valid WAV payload for deterministic Mock Mode responses."""
    buffer = io.BytesIO()
    num_frames = int(sample_rate * (duration_ms / 1000.0))
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * num_frames)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _get_or_create_session(
    db: Session,
    session_id: str | None,
    user_id: str | None,
    language_code: str,
    is_mock: bool,
) -> ConversationSession:
    session = db.get(ConversationSession, session_id) if session_id else None
    if session is not None:
        return session

    session = ConversationSession(
        id=session_id if session_id else str(uuid4()),
        user_id=user_id,
        language_code=language_code,
        is_mock=is_mock,
    )
    db.add(session)
    db.flush()
    return session


def _load_recent_context(db: Session, session_id: str) -> list[dict[str, str]]:
    """Retrieve brief recent turn metadata to preserve multi-turn continuity."""
    stmt = (
        select(ConversationEvent)
        .where(
            ConversationEvent.session_id == session_id,
            ConversationEvent.event_type.in_(["user_turn", "assistant_turn"]),
        )
        .order_by(ConversationEvent.created_at.desc())
        .limit(_MAX_HISTORY_EVENTS)
    )
    rows = list(reversed(db.scalars(stmt).all()))
    history: list[dict[str, str]] = []
    for row in rows:
        role = "user" if row.event_type == "user_turn" else "assistant"
        history.append({"role": role, "content": row.summary_text})
    return history


def _record_turn_events(
    db: Session,
    session: ConversationSession,
    language_code: str,
    user_summary: str,
    assistant_summary: str,
    is_mock: bool,
) -> None:
    session.language_code = language_code
    db.add(
        ConversationEvent(
            session_id=session.id,
            event_type="mock_turn" if is_mock else "user_turn",
            summary_text=user_summary,
            language_code=language_code,
            is_mock=is_mock,
        )
    )
    if not is_mock:
        db.add(
            ConversationEvent(
                session_id=session.id,
                event_type="assistant_turn",
                summary_text=assistant_summary,
                language_code=language_code,
                is_mock=False,
            )
        )
    db.commit()


async def run_audio_voice_turn(
    audio: ValidatedAudio,
    language_hint: str,
    session_id: str | None,
    user_id: str | None,
    db: Session,
    settings: Settings,
    http_client: SarvamHttpClient | None = None,
) -> VoiceAudioTurnResponse:
    """Execute the complete audio voice-turn pipeline (live Sarvam or Mock Mode)."""
    correlation_id = str(uuid4())

    if settings.sakhie_mock_mode:
        resolved_lang: SupportedLanguage = (
            language_hint  # type: ignore[assignment]
            if language_hint in ("hi-IN", "kn-IN", "en-IN")
            else "en-IN"
        )
        session = _get_or_create_session(
            db=db,
            session_id=session_id,
            user_id=user_id,
            language_code=resolved_lang,
            is_mock=True,
        )
        mock_transcript = f"[mock transcript for {audio.filename}]"
        reply_text = _MOCK_AUDIO_REPLIES[resolved_lang]
        _record_turn_events(
            db=db,
            session=session,
            language_code=resolved_lang,
            user_summary=f"Mock audio turn ({resolved_lang}, {len(audio.data)} bytes)",
            assistant_summary=reply_text,
            is_mock=True,
        )
        logger.info(
            "Processed mock audio turn (request_id=%s, lang=%s)",
            correlation_id,
            resolved_lang,
        )
        return VoiceAudioTurnResponse(
            request_id=correlation_id,
            session_id=session.id,
            transcript=mock_transcript,
            detected_language=resolved_lang,
            language_probability=None,
            reply_text=reply_text,
            audio_base64=_build_silent_wav_base64(),
            audio_format="wav",
            providers=VoicePipelineMetadata(
                stt=ProviderStepMetadata(provider="mock", model="mock-stt"),
                chat=ProviderStepMetadata(provider="mock", model="mock-chat"),
                tts=ProviderStepMetadata(provider="mock", model="mock-tts"),
            ),
            is_mock=True,
            notice=(
                "Mock mode active: no real Sarvam AI STT, chat, or TTS call occurred. "
                "Returned audio is a short silent placeholder WAV."
            ),
        )

    owns_client = http_client is None
    client = http_client or SarvamHttpClient(settings=settings)
    try:
        stt_provider = SarvamSTTProvider(http_client=client, settings=settings)
        chat_provider = SarvamChatProvider(http_client=client, settings=settings)
        tts_provider = SarvamTTSProvider(http_client=client, settings=settings)

        # 1. Speech-to-text (Sarvam saaras:v4)
        stt_result = await stt_provider.transcribe(
            audio_bytes=audio.data,
            filename=audio.filename,
            content_type=audio.content_type,
            language_code=language_hint,
        )

        # 2. Retrieve conversation context
        session = _get_or_create_session(
            db=db,
            session_id=session_id,
            user_id=user_id,
            language_code=stt_result.language_code,
            is_mock=False,
        )
        history = _load_recent_context(db=db, session_id=session.id)

        # 3. Conversation intelligence (Sarvam sarvam-105b-conversations)
        chat_result = await chat_provider.generate_reply(
            transcript=stt_result.transcript,
            language_code=stt_result.language_code,
            history=history,
            session_id=session.id,
        )

        # 4. Text-to-speech (Sarvam bulbul:v4-flash)
        tts_result = await tts_provider.synthesize(
            text=chat_result.reply_text,
            language_code=stt_result.language_code,
        )

        # 5. Persist minimal session events (never store raw audio bytes)
        _record_turn_events(
            db=db,
            session=session,
            language_code=stt_result.language_code,
            user_summary=stt_result.transcript,
            assistant_summary=chat_result.reply_text,
            is_mock=False,
        )

        logger.info(
            "Processed live Sarvam voice turn (request_id=%s, lang=%s)",
            correlation_id,
            stt_result.language_code,
        )

        return VoiceAudioTurnResponse(
            request_id=correlation_id,
            session_id=session.id,
            transcript=stt_result.transcript,
            detected_language=stt_result.language_code,  # type: ignore[arg-type]
            language_probability=stt_result.language_probability,
            reply_text=chat_result.reply_text,
            audio_base64=tts_result.audio_base64,
            audio_format=tts_result.audio_format,
            providers=VoicePipelineMetadata(
                stt=ProviderStepMetadata(
                    provider="sarvam",
                    model=stt_result.model,
                    request_id=stt_result.request_id,
                ),
                chat=ProviderStepMetadata(
                    provider="sarvam",
                    model=chat_result.model,
                    request_id=chat_result.request_id,
                ),
                tts=ProviderStepMetadata(
                    provider="sarvam",
                    model=tts_result.model,
                    request_id=tts_result.request_id,
                    speaker=tts_result.speaker,
                ),
            ),
            is_mock=False,
            notice="Processed via live Sarvam AI STT, chat completions, and TTS.",
        )
    finally:
        if owns_client:
            await client.aclose()
