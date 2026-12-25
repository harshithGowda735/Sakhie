"""Sarvam AI Speech-to-Text provider (saaras:v4)."""

from dataclasses import dataclass

from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.providers.sarvam_http import SarvamHttpClient

SUPPORTED_LANGUAGES = {"hi-IN", "kn-IN", "en-IN"}


@dataclass(frozen=True)
class STTResult:
    """Validated result from Sarvam Speech-to-Text."""

    transcript: str
    language_code: str
    language_probability: float | None
    request_id: str | None
    model: str


class SarvamSTTProvider:
    """Calls POST /speech-to-text using the documented multipart/form-data schema."""

    def __init__(self, http_client: SarvamHttpClient, settings: Settings) -> None:
        self._http = http_client
        self._settings = settings

    async def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        language_code: str | None = None,
    ) -> STTResult:
        data: dict[str, str] = {
            "model": self._settings.sarvam_stt_model,
            "mode": self._settings.sarvam_stt_mode,
        }
        # Passing "unknown" triggers Sarvam automatic language detection.
        if language_code and language_code != "unknown":
            if language_code not in SUPPORTED_LANGUAGES:
                raise AppError(
                    code="unsupported_language",
                    message=f"Unsupported language code: {language_code}. Use hi-IN, kn-IN, en-IN, or unknown.",
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                )
            data["language_code"] = language_code
        else:
            data["language_code"] = "unknown"

        files = {
            "file": (filename, audio_bytes, content_type),
        }

        body = await self._http.post_multipart(
            path="/speech-to-text",
            files=files,
            data=data,
            stage="stt",
        )

        transcript = body.get("transcript")
        if not isinstance(transcript, str) or not transcript.strip():
            raise AppError(
                code="empty_transcription",
                message="Could not transcribe any clear speech from the audio.",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        detected_lang = body.get("language_code")
        if not isinstance(detected_lang, str) or detected_lang not in SUPPORTED_LANGUAGES:
            raise AppError(
                code="unsupported_language",
                message=f"Detected language '{detected_lang}' is not supported by Sakhie.",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        prob_raw = body.get("language_probability")
        probability = float(prob_raw) if isinstance(prob_raw, (int, float)) else None
        req_id = body.get("request_id") if isinstance(body.get("request_id"), str) else None

        return STTResult(
            transcript=transcript.strip(),
            language_code=detected_lang,
            language_probability=probability,
            request_id=req_id,
            model=self._settings.sarvam_stt_model,
        )
