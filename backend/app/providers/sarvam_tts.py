"""Sarvam AI Text-to-Speech provider (bulbul:v4-flash)."""

import base64
from dataclasses import dataclass

from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.providers.sarvam_http import SarvamHttpClient


@dataclass(frozen=True)
class TTSResult:
    """Validated result from Sarvam Text-to-Speech."""

    audio_base64: str
    request_id: str | None
    model: str
    speaker: str
    sample_rate: int
    audio_format: str = "wav"


class SarvamTTSProvider:
    """Calls POST /text-to-speech with explicit model and persona speaker ID."""

    def __init__(self, http_client: SarvamHttpClient, settings: Settings) -> None:
        self._http = http_client
        self._settings = settings

    async def synthesize(
        self,
        text: str,
        language_code: str,
        speaker: str | None = None,
    ) -> TTSResult:
        cleaned = text.strip()
        if not cleaned:
            raise AppError(
                code="tts_empty_text",
                message="Cannot synthesize empty text.",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        if len(cleaned) > self._settings.sarvam_max_tts_chars:
            raise AppError(
                code="tts_text_too_long",
                message=(
                    f"TTS text exceeds the {self._settings.sarvam_max_tts_chars}-character "
                    "REST limit."
                ),
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        selected_speaker = (speaker or self._settings.speaker_for_language(language_code)).strip()
        if not selected_speaker:
            raise AppError(
                code="tts_missing_speaker",
                message="A valid Sarvam TTS speaker ID must be specified.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        payload = {
            "text": cleaned,
            "language_code": language_code,
            "model": self._settings.sarvam_tts_model,
            "speaker": selected_speaker,
            "speech_sample_rate": self._settings.sarvam_tts_sample_rate,
        }

        body = await self._http.post_json(
            path="/text-to-speech",
            payload=payload,
            stage="tts",
        )

        audios = body.get("audios")
        if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
            raise AppError(
                code="sarvam_invalid_response",
                message="Sarvam TTS returned no audio data.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        audio_b64 = audios[0].strip()
        try:
            decoded = base64.b64decode(audio_b64, validate=True)
            if not decoded:
                raise ValueError("empty decoded audio")
        except Exception as exc:
            raise AppError(
                code="sarvam_invalid_response",
                message="Sarvam TTS returned invalid base64 audio.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        req_id = body.get("request_id") if isinstance(body.get("request_id"), str) else None
        return TTSResult(
            audio_base64=audio_b64,
            request_id=req_id,
            model=self._settings.sarvam_tts_model,
            speaker=selected_speaker,
            sample_rate=self._settings.sarvam_tts_sample_rate,
            audio_format="wav",
        )
