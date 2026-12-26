"""Groq OpenAI-compatible text reasoning provider.

Groq is used strictly as a text reasoning fallback (or screen-agent option).
Speech (STT and TTS) always remains on Sarvam AI.
"""

from typing import Any

import httpx
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.providers.sarvam_chat import ChatResult, build_sakhie_system_prompt

logger = get_logger("sakhie.groq.chat")

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class GroqChatProvider:
    """Calls OpenAI-compatible POST /chat/completions on Groq."""

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings
        self._owns_client = client is None
        if client is None:
            timeout = httpx.Timeout(
                timeout=settings.groq_timeout_seconds,
                connect=settings.groq_connect_timeout_seconds,
            )
            self._client = httpx.AsyncClient(
                base_url=settings.groq_base_url,
                timeout=timeout,
            )
        else:
            self._client = client

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    def is_configured(self) -> bool:
        return bool(self._settings.groq_api_key.strip() and self._settings.groq_model.strip())

    def _headers(self) -> dict[str, str]:
        api_key = self._settings.groq_api_key.strip()
        if not api_key:
            raise AppError(
                code="groq_missing_api_key",
                message="GROQ_API_KEY is not configured.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    async def list_models(self) -> list[dict[str, Any]]:
        """Query GET /models with the configured Groq key."""
        try:
            response = await self._client.get("/models", headers=self._headers())
        except httpx.TimeoutException as exc:
            raise AppError(
                code="groq_timeout",
                message="Groq models request timed out.",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        except httpx.RequestError as exc:
            raise AppError(
                code="groq_network_error",
                message="Unable to reach Groq models endpoint.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        if response.status_code in (401, 403):
            raise AppError(
                code="groq_auth_error",
                message="Groq API authentication failed. Verify GROQ_API_KEY.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        if response.status_code >= 400:
            raise AppError(
                code="groq_provider_error",
                message=f"Groq models endpoint returned HTTP {response.status_code}.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        body = response.json()
        data = body.get("data")
        return data if isinstance(data, list) else []

    async def generate_reply(
        self,
        transcript: str,
        language_code: str,
        history: list[dict[str, str]] | None = None,
        session_id: str | None = None,
        memory_context: str | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> ChatResult:
        model_name = self._settings.groq_model.strip()
        if not model_name:
            raise AppError(
                code="groq_missing_model",
                message="GROQ_MODEL is not configured. Query GET /models and set GROQ_MODEL.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        messages: list[dict[str, str]] = [
            {"role": "system", "content": build_sakhie_system_prompt(language_code)}
        ]
        if memory_context:
            messages.append({"role": "system", "content": memory_context})
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": transcript})

        payload: dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": 180,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools

        try:
            response = await self._client.post(
                "/chat/completions",
                json=payload,
                headers=self._headers(),
            )
        except httpx.TimeoutException as exc:
            logger.warning("Groq chat timeout")
            raise AppError(
                code="groq_timeout",
                message="Groq chat request timed out.",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        except httpx.RequestError as exc:
            logger.warning("Groq chat network error")
            raise AppError(
                code="groq_network_error",
                message="Unable to reach Groq chat service.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        if response.status_code == 429:
            raise AppError(
                code="groq_rate_limited",
                message="Groq chat rate limit exceeded.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if response.status_code in (401, 403):
            raise AppError(
                code="groq_auth_error",
                message="Groq API authentication failed. Verify GROQ_API_KEY.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        if response.status_code >= 400:
            raise AppError(
                code="groq_provider_error",
                message=f"Groq chat returned HTTP {response.status_code}.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        body = response.json()
        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AppError(
                code="groq_invalid_response",
                message="Groq chat returned no choices.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise AppError(
                code="groq_invalid_response",
                message="Groq chat returned an empty assistant message.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        req_id = body.get("id") if isinstance(body.get("id"), str) else None
        resolved_model = body.get("model") if isinstance(body.get("model"), str) else model_name
        return ChatResult(
            reply_text=content.strip(),
            request_id=req_id,
            model=resolved_model,
            provider="groq",
        )

    async def generate_structured_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 220,
    ) -> ChatResult:
        """Call Groq chat completions with a dedicated JSON tool-selection prompt."""
        model_name = self._settings.groq_model.strip()
        if not model_name:
            raise AppError(
                code="groq_missing_model",
                message="GROQ_MODEL is not configured. Query GET /models and set GROQ_MODEL.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        payload: dict[str, Any] = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.0,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
            "stream": False,
        }
        try:
            response = await self._client.post(
                "/chat/completions",
                json=payload,
                headers=self._headers(),
            )
        except httpx.TimeoutException as exc:
            raise AppError(
                code="groq_timeout",
                message="Groq tool selection request timed out.",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        except httpx.RequestError as exc:
            raise AppError(
                code="groq_network_error",
                message="Unable to reach Groq tool selection service.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        if response.status_code == 429:
            raise AppError(
                code="groq_rate_limited",
                message="Groq rate limit exceeded.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if response.status_code in (401, 403):
            raise AppError(
                code="groq_auth_error",
                message="Groq API authentication failed. Verify GROQ_API_KEY.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        if response.status_code >= 400:
            raise AppError(
                code="groq_provider_error",
                message=f"Groq tool selection returned HTTP {response.status_code}.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        body = response.json()
        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AppError(
                code="groq_invalid_response",
                message="Groq tool selection returned no choices.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise AppError(
                code="groq_invalid_response",
                message="Groq tool selection returned an empty message.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        req_id = body.get("id") if isinstance(body.get("id"), str) else None
        resolved_model = body.get("model") if isinstance(body.get("model"), str) else model_name
        return ChatResult(
            reply_text=content.strip(),
            request_id=req_id,
            model=resolved_model,
            provider="groq",
        )
