"""Voice pipeline routes (real audio pipeline + text-only mock testing endpoint)."""

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import ensure_user_exists, optional_dev_user_id
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.db.session import get_db
from app.providers.sarvam_http import SarvamHttpClient
from app.schemas.voice import (
    LanguageHint,
    VoiceAudioTurnResponse,
    VoiceTurnRequest,
    VoiceTurnResponse,
)
from app.services.audio_validation import validate_audio_upload
from app.services.speech_mock import process_mock_voice_turn
from app.services.voice_pipeline import run_audio_voice_turn

router = APIRouter(prefix="/voice", tags=["voice"])


def get_sarvam_http_client(request: Request) -> SarvamHttpClient | None:
    """Return the shared async Sarvam HTTP client stored on app state, if active."""
    return getattr(request.app.state, "sarvam_http_client", None)


@router.post("/audio-turn", response_model=VoiceAudioTurnResponse)
async def voice_audio_turn(
    audio: UploadFile = File(..., description="Audio recording (up to 30 seconds)."),
    language_code: LanguageHint = Form(
        default="unknown",
        description="Optional language hint: hi-IN, kn-IN, en-IN, or unknown (auto-detect).",
    ),
    session_id: str | None = Form(
        default=None,
        description="Optional conversation session identifier.",
    ),
    user_id: str | None = Form(
        default=None,
        description="Optional user identifier (or pass X-User-Id header).",
    ),
    idempotency_key: str | None = Form(
        default=None,
        description="Optional idempotency key to prevent duplicate turns on retry.",
    ),
    header_user_id: str | None = Depends(optional_dev_user_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    sarvam_client: SarvamHttpClient | None = Depends(get_sarvam_http_client),
) -> VoiceAudioTurnResponse:
    """Process an uploaded audio file through the full STT -> Orchestrator -> TTS pipeline.

    Never accepts a client-supplied transcript. In Mock Mode, returns a clearly
    marked placeholder response with a short silent WAV payload.
    """
    raw_bytes = await audio.read()
    validated = validate_audio_upload(
        audio_bytes=raw_bytes,
        filename=audio.filename,
        content_type=audio.content_type,
        settings=settings,
    )
    resolved_user_id = header_user_id or ((user_id or "").strip() or None)
    if resolved_user_id and header_user_id is None:
        ensure_user_exists(db=db, user_id=resolved_user_id, settings=settings)

    return await run_audio_voice_turn(
        audio=validated,
        language_hint=language_code,
        session_id=session_id,
        user_id=resolved_user_id,
        db=db,
        settings=settings,
        http_client=sarvam_client,
        idempotency_key=idempotency_key,
    )


@router.post("/turn", response_model=VoiceTurnResponse)
def voice_turn(
    payload: VoiceTurnRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> VoiceTurnResponse:
    """Text-only Stage 1 mock testing endpoint (NOT proof of real STT).

    Returns 501 in live mode; clients should use POST /api/v1/voice/audio-turn.
    """
    if not settings.sakhie_mock_mode:
        raise AppError(
            code="sarvam_not_implemented",
            message=(
                "Text-only /api/v1/voice/turn is only available in Mock Mode. "
                "Use POST /api/v1/voice/audio-turn with an audio upload for live Sarvam AI."
            ),
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
        )

    return process_mock_voice_turn(payload=payload, db=db)
