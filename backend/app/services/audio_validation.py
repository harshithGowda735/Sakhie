"""Audio upload validation for Sarvam STT REST constraints."""

import io
import wave
from dataclasses import dataclass
from pathlib import Path

from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError

# Formats documented as supported by Sarvam POST /speech-to-text (saaras:v4).
SUPPORTED_AUDIO_EXTENSIONS: dict[str, str] = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".opus": "audio/opus",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".aiff": "audio/aiff",
    ".amr": "audio/amr",
    ".wma": "audio/x-ms-wma",
    ".webm": "audio/webm",
}

SUPPORTED_MIME_PREFIXES = (
    "audio/",
    "video/mp4",
    "video/webm",
)


@dataclass(frozen=True)
class ValidatedAudio:
    """Validated audio upload metadata ready for STT submission."""

    data: bytes
    filename: str
    content_type: str
    duration_seconds: float | None


def validate_audio_upload(
    audio_bytes: bytes,
    filename: str | None,
    content_type: str | None,
    settings: Settings,
) -> ValidatedAudio:
    """Validate audio presence, format, byte size, and WAV duration (<= 30s)."""
    if not audio_bytes:
        raise AppError(
            code="invalid_audio",
            message="Uploaded audio file is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if len(audio_bytes) > settings.sarvam_max_audio_bytes:
        raise AppError(
            code="audio_too_large",
            message=(
                f"Audio file exceeds the maximum upload size of "
                f"{settings.sarvam_max_audio_bytes // (1024 * 1024)} MB."
            ),
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    safe_name = Path(filename or "audio.wav").name
    ext = Path(safe_name).suffix.lower()
    normalized_ct = (content_type or "").split(";")[0].strip().lower()

    if ext in SUPPORTED_AUDIO_EXTENSIONS:
        resolved_ct = (
            normalized_ct
            if normalized_ct.startswith(SUPPORTED_MIME_PREFIXES)
            else SUPPORTED_AUDIO_EXTENSIONS[ext]
        )
    elif normalized_ct.startswith(SUPPORTED_MIME_PREFIXES):
        resolved_ct = normalized_ct
    else:
        raise AppError(
            code="unsupported_audio_format",
            message=(
                "Unsupported audio format. Supported formats include WAV, MP3, "
                "AAC, FLAC, OGG, Opus, M4A, MP4, AIFF, AMR, WMA, and WebM."
            ),
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        )

    duration_seconds: float | None = None
    if ext == ".wav" or resolved_ct in {"audio/wav", "audio/x-wav", "audio/wave"}:
        duration_seconds = _parse_wav_duration(audio_bytes)
        if duration_seconds > settings.sarvam_max_audio_duration_seconds:
            raise AppError(
                code="audio_too_long",
                message=(
                    f"Audio duration ({duration_seconds:.1f}s) exceeds the "
                    f"{settings.sarvam_max_audio_duration_seconds:.0f}-second "
                    "Sarvam REST limit."
                ),
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

    return ValidatedAudio(
        data=audio_bytes,
        filename=safe_name,
        content_type=resolved_ct,
        duration_seconds=duration_seconds,
    )


def _parse_wav_duration(audio_bytes: bytes) -> float:
    """Inspect a WAV header using stdlib wave module to enforce the 30s limit."""
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            frame_rate = wf.getframerate()
            if frame_rate <= 0:
                raise ValueError("invalid sample rate")
            return wf.getnframes() / float(frame_rate)
    except Exception as exc:
        raise AppError(
            code="invalid_audio",
            message="Uploaded WAV file could not be parsed or is corrupted.",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc
