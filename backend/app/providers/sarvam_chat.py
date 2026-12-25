"""Sarvam AI Conversation provider (sarvam-105b-conversations)."""

from dataclasses import dataclass
from typing import Any

from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.providers.sarvam_http import SarvamHttpClient

_LANGUAGE_NAMES = {
    "hi-IN": "Hindi",
    "kn-IN": "Kannada",
    "en-IN": "English",
}


def build_sakhie_system_prompt(language_code: str) -> str:
    """Build transparent, elderly-friendly system instructions for Sakhie."""
    language_name = _LANGUAGE_NAMES.get(language_code, "English")
    return (
        "You are Sakhie, a warm, patient, and respectful AI voice companion "
        "designed to help elderly users in India. "
        f"Always respond concisely in {language_name} (matching the user's natural "
        "tone and code-mixing if helpful) using simple, non-technical words suitable "
        "for spoken audio. "
        "Identify yourself as Sakhie when appropriate; never pretend to be a family "
        "member or doctor. "
        "Keep answers short (1-3 sentences). "
        "If a request is unclear, ask one gentle clarifying question. "
        "Never claim you have placed a call, booked a ride, opened an app, or "
        "completed a phone action—explain clearly that phone action execution is "
        "not active yet or ask how else you can help. "
        "Never recommend changing, skipping, or doubling prescribed medication."
    )


@dataclass(frozen=True)
class ChatResult:
    """Validated result from Sarvam chat completions."""

    reply_text: str
    request_id: str | None
    model: str


class SarvamChatProvider:
    """Calls POST /v2/chat/completions using the OpenAI-compatible schema."""

    def __init__(self, http_client: SarvamHttpClient, settings: Settings) -> None:
        self._http = http_client
        self._settings = settings

    async def generate_reply(
        self,
        transcript: str,
        language_code: str,
        history: list[dict[str, str]] | None = None,
        session_id: str | None = None,
        memory_context: str | None = None,
    ) -> ChatResult:
        messages: list[dict[str, str]] = [
            {"role": "system", "content": build_sakhie_system_prompt(language_code)}
        ]
        if memory_context:
            messages.append({"role": "system", "content": memory_context})
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": transcript})

        payload: dict[str, Any] = {
            "model": self._settings.sarvam_chat_model,
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": 180,
            "stream": False,
        }

        extra_headers = {"x-session-affinity": session_id} if session_id else None
        body = await self._http.post_json(
            path="/v2/chat/completions",
            payload=payload,
            extra_headers=extra_headers,
            stage="chat",
        )

        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AppError(
                code="sarvam_invalid_response",
                message="Sarvam chat returned no choices.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise AppError(
                code="sarvam_invalid_response",
                message="Sarvam chat returned an empty assistant message.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        req_id = body.get("id") if isinstance(body.get("id"), str) else None
        model = body.get("model") if isinstance(body.get("model"), str) else self._settings.sarvam_chat_model

        return ChatResult(
            reply_text=content.strip(),
            request_id=req_id,
            model=model,
        )
