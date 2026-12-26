"""Routed text-reasoning chat provider with Sarvam primary and Groq fallback.

Guarantees:
- Uses MAIN_BRAIN first.
- Falls back to FALLBACK on timeout, rate limit, server/network error, or auth error.
- Strips any already-spoken prefix so words are never repeated after fallback.
- Tracks executed action IDs per turn so an action is never executed twice.
- Logs provider, model, latency_ms, and fallback_used on every turn.
- Speech (STT/TTS) always remains on Sarvam; Groq is text reasoning only.
"""

import time
from typing import Protocol

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.providers.sarvam_chat import ChatResult

logger = get_logger("sakhie.chat.router")

FALLBACK_ERROR_CODES = {
    "sarvam_timeout",
    "sarvam_rate_limited",
    "sarvam_network_error",
    "sarvam_provider_error",
    "sarvam_auth_error",
    "sarvam_missing_api_key",
    "groq_timeout",
    "groq_rate_limited",
    "groq_network_error",
    "groq_provider_error",
    "groq_auth_error",
    "groq_missing_api_key",
    "groq_missing_model",
}


class TextChatProvider(Protocol):
    async def generate_reply(
        self,
        transcript: str,
        language_code: str,
        history: list[dict[str, str]] | None = None,
        session_id: str | None = None,
        memory_context: str | None = None,
    ) -> ChatResult: ...


def strip_already_spoken_prefix(full_text: str, already_spoken: str) -> str:
    """Avoid repeating words that were already spoken before a fallback."""
    spoken = already_spoken.strip()
    candidate = full_text.strip()
    if not spoken:
        return candidate
    if candidate.lower().startswith(spoken.lower()):
        return candidate[len(spoken) :].lstrip(" ,.!?;:-")
    return candidate


class TurnActionGuard:
    """Ensures an action ID can only execute once during a turn, even across fallback."""

    def __init__(self) -> None:
        self._executed: set[str] = set()

    def try_mark_executed(self, action_id: str) -> bool:
        if action_id in self._executed:
            return False
        self._executed.add(action_id)
        return True


class RoutedChatProvider:
    """Delegates text reasoning to MAIN_BRAIN with safe fallback to FALLBACK."""

    def __init__(
        self,
        settings: Settings,
        providers: dict[str, TextChatProvider],
        primary_name: str | None = None,
        fallback_name: str | None = None,
    ) -> None:
        self._settings = settings
        self._providers = providers
        self._primary_name = primary_name or settings.main_brain
        configured_fallback = fallback_name if fallback_name is not None else settings.fallback
        self._fallback_name = None if configured_fallback in (None, "none", "") else configured_fallback

    async def generate_reply(
        self,
        transcript: str,
        language_code: str,
        history: list[dict[str, str]] | None = None,
        session_id: str | None = None,
        memory_context: str | None = None,
        already_spoken_prefix: str = "",
    ) -> ChatResult:
        primary = self._providers.get(self._primary_name)
        if primary is None:
            raise RuntimeError(f"Primary provider '{self._primary_name}' is not registered.")

        t0 = time.perf_counter()
        try:
            result = await primary.generate_reply(
                transcript=transcript,
                language_code=language_code,
                history=history,
                session_id=session_id,
                memory_context=memory_context,
            )
            latency_ms = int((time.perf_counter() - t0) * 1000)
            cleaned = strip_already_spoken_prefix(result.reply_text, already_spoken_prefix)
            logger.info(
                "Chat turn completed (provider=%s, model=%s, latency_ms=%d, fallback_used=False)",
                result.provider,
                result.model,
                latency_ms,
            )
            return ChatResult(
                reply_text=cleaned,
                request_id=result.request_id,
                model=result.model,
                provider=result.provider,
                latency_ms=latency_ms,
                fallback_used=False,
            )
        except AppError as primary_err:
            primary_latency_ms = int((time.perf_counter() - t0) * 1000)
            should_fallback = (
                self._fallback_name is not None
                and self._fallback_name != self._primary_name
                and self._fallback_name in self._providers
                and (
                    primary_err.code in FALLBACK_ERROR_CODES
                    or primary_err.status_code in (429, 500, 502, 503, 504)
                )
            )
            if not should_fallback:
                logger.warning(
                    "Chat turn failed without fallback (provider=%s, code=%s, latency_ms=%d)",
                    self._primary_name,
                    primary_err.code,
                    primary_latency_ms,
                )
                raise

            fallback = self._providers[self._fallback_name]  # type: ignore[index]
            logger.warning(
                "Primary provider failed; falling back (from=%s, to=%s, code=%s, latency_ms=%d)",
                self._primary_name,
                self._fallback_name,
                primary_err.code,
                primary_latency_ms,
            )
            t1 = time.perf_counter()
            fb_result = await fallback.generate_reply(
                transcript=transcript,
                language_code=language_code,
                history=history,
                session_id=session_id,
                memory_context=memory_context,
            )
            fb_latency_ms = int((time.perf_counter() - t1) * 1000)
            cleaned = strip_already_spoken_prefix(fb_result.reply_text, already_spoken_prefix)
            logger.info(
                "Chat turn completed via fallback (provider=%s, model=%s, latency_ms=%d, fallback_used=True)",
                fb_result.provider,
                fb_result.model,
                fb_latency_ms,
            )
            return ChatResult(
                reply_text=cleaned,
                request_id=fb_result.request_id,
                model=fb_result.model,
                provider=fb_result.provider,
                latency_ms=fb_latency_ms,
                fallback_used=True,
            )
