"""End-to-end voice turn pipeline delegating orchestration to ConversationOrchestrator."""

import base64
import io
import wave
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import get_logger
from app.providers.chat_router import RoutedChatProvider
from app.providers.groq_chat import GroqChatProvider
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
from app.services.conversation_orchestrator import ConversationOrchestrator

logger = get_logger("sakhie.voice.pipeline")

_MOCK_AUDIO_REPLIES: dict[SupportedLanguage, str] = {
    "hi-IN": "Namaste, main Sakhie hoon. Yeh mock mode audio response hai.",
    "kn-IN": "Namaskara, naanu Sakhie. Idu mock mode audio prathikriye.",
    "en-IN": "Hello, I am Sakhie. This is a mock mode audio response.",
}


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


async def run_audio_voice_turn(
    audio: ValidatedAudio,
    language_hint: str,
    session_id: str | None,
    user_id: str | None,
    db: Session,
    settings: Settings,
    http_client: SarvamHttpClient | None = None,
    idempotency_key: str | None = None,
) -> VoiceAudioTurnResponse:
    """Execute: Audio -> Validate -> STT -> Orchestrator -> TTS -> Audio response."""
    correlation_id = str(uuid4())
    orchestrator = ConversationOrchestrator(settings=settings)

    if settings.sakhie_mock_mode:
        resolved_lang: SupportedLanguage = (
            language_hint  # type: ignore[assignment]
            if language_hint in ("hi-IN", "kn-IN", "en-IN")
            else "en-IN"
        )
        mock_transcript = f"[mock transcript for {audio.filename}]"
        turn = await orchestrator.process_turn(
            db=db,
            transcript=mock_transcript,
            language_code=resolved_lang,
            user_id=user_id,
            session_id=session_id,
            is_mock=True,
            mock_reply_text=_MOCK_AUDIO_REPLIES[resolved_lang],
            idempotency_key=idempotency_key,
        )
        logger.info(
            "Processed mock audio turn (request_id=%s, lang=%s, replayed=%s)",
            correlation_id,
            resolved_lang,
            turn.replayed,
        )
        return VoiceAudioTurnResponse(
            request_id=correlation_id,
            session_id=turn.session_id,
            transcript=mock_transcript,
            detected_language=resolved_lang,
            language_probability=None,
            reply_text=turn.reply_text,
            audio_base64=_build_silent_wav_base64(),
            audio_format="wav",
            providers=VoicePipelineMetadata(
                stt=ProviderStepMetadata(provider="mock", model="mock-stt"),
                chat=ProviderStepMetadata(provider="mock", model="mock-chat"),
                tts=ProviderStepMetadata(provider="mock", model="mock-tts"),
            ),
            family_message=turn.family_message,
            music_action=turn.music_action,
            is_mock=True,
            notice=(
                "Mock mode active: no real Sarvam AI STT, chat, or TTS call occurred. "
                "Returned audio is a short silent placeholder WAV."
            ),
        )

    owns_client = http_client is None
    client = http_client or SarvamHttpClient(settings=settings)
    groq_provider = GroqChatProvider(settings=settings) if settings.groq_api_key.strip() else None
    try:
        stt_provider = SarvamSTTProvider(http_client=client, settings=settings)
        sarvam_chat = SarvamChatProvider(http_client=client, settings=settings)
        providers: dict[str, object] = {"sarvam": sarvam_chat}
        if groq_provider is not None and groq_provider.is_configured():
            providers["groq"] = groq_provider
        chat_provider = RoutedChatProvider(
            settings=settings,
            providers=providers,  # type: ignore[arg-type]
        )
        tts_provider = SarvamTTSProvider(http_client=client, settings=settings)

        # 1. Speech-to-text (Sarvam saaras:v4)
        stt_result = await stt_provider.transcribe(
            audio_bytes=audio.data,
            filename=audio.filename,
            content_type=audio.content_type,
            language_code=language_hint,
        )

        # 2. Orchestrate session, context, memory retrieval, chat, persistence, extraction
        turn = await orchestrator.process_turn(
            db=db,
            transcript=stt_result.transcript,
            language_code=stt_result.language_code,
            user_id=user_id,
            session_id=session_id,
            is_mock=False,
            chat_provider=chat_provider,
            idempotency_key=idempotency_key,
        )

        # 3. Text-to-speech (Sarvam bulbul:v3)
        tts_result = await tts_provider.synthesize(
            text=turn.reply_text,
            language_code=stt_result.language_code,
        )

        logger.info(
            "Processed live Sarvam voice turn (request_id=%s, lang=%s, memories=%d, extracted=%d, replayed=%s)",
            correlation_id,
            stt_result.language_code,
            len(turn.retrieved_memory_ids),
            turn.extracted_memories_count,
            turn.replayed,
        )

        return VoiceAudioTurnResponse(
            request_id=correlation_id,
            session_id=turn.session_id,
            transcript=stt_result.transcript,
            detected_language=stt_result.language_code,  # type: ignore[arg-type]
            language_probability=stt_result.language_probability,
            reply_text=turn.reply_text,
            audio_base64=tts_result.audio_base64,
            audio_format=tts_result.audio_format,
            providers=VoicePipelineMetadata(
                stt=ProviderStepMetadata(
                    provider="sarvam",
                    model=stt_result.model,
                    request_id=stt_result.request_id,
                ),
                chat=ProviderStepMetadata(
                    provider=turn.chat_provider,
                    model=turn.chat_model,
                    request_id=turn.chat_request_id,
                ),
                tts=ProviderStepMetadata(
                    provider="sarvam",
                    model=tts_result.model,
                    request_id=tts_result.request_id,
                    speaker=tts_result.speaker,
                ),
            ),
            family_message=turn.family_message,
            music_action=turn.music_action,
            is_mock=False,
            notice="Processed via live Sarvam AI STT, chat completions, and TTS.",
        )
    finally:
        if groq_provider is not None:
            await groq_provider.aclose()
        if owns_client:
            await client.aclose()
