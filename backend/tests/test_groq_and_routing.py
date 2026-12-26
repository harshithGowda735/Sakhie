"""Tests for Groq provider, Sarvam->Groq fallback routing, non-repeat & single-action guards."""

import asyncio
import json
import logging

import httpx
import pytest
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.providers.chat_router import (
    RoutedChatProvider,
    TurnActionGuard,
    strip_already_spoken_prefix,
)
from app.providers.groq_chat import GroqChatProvider
from app.providers.sarvam_chat import ChatResult, SarvamChatProvider
from app.providers.sarvam_http import SarvamHttpClient


def test_groq_chat_provider_openai_compatible_request_and_response():
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "id": "groq-req-1",
                "model": "llama-bench-model",
                "choices": [{"message": {"role": "assistant", "content": "Hello Amma!"}}],
            },
        )

    settings = Settings(
        app_env="test",
        sakhie_mock_mode=True,
        groq_api_key="gsk-test-key",
        groq_base_url="https://api.groq.com/openai/v1",
        groq_model="llama-bench-model",
    )
    async_client = httpx.AsyncClient(
        base_url=settings.groq_base_url,
        transport=httpx.MockTransport(handler),
    )
    provider = GroqChatProvider(settings=settings, client=async_client)

    result = asyncio.run(provider.generate_reply("Namaste", "en-IN"))
    asyncio.run(async_client.aclose())

    assert result.provider == "groq"
    assert result.model == "llama-bench-model"
    assert result.reply_text == "Hello Amma!"
    assert captured["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert captured["auth"] == "Bearer gsk-test-key"
    assert captured["body"]["model"] == "llama-bench-model"


def test_router_uses_main_brain_and_logs_provider_model_latency(caplog):
    class FakeProvider:
        def __init__(self, name: str, model: str, reply: str) -> None:
            self.name = name
            self.model = model
            self.reply = reply
            self.calls = 0

        async def generate_reply(self, *args, **kwargs) -> ChatResult:
            self.calls += 1
            return ChatResult(
                reply_text=self.reply,
                request_id=f"{self.name}-1",
                model=self.model,
                provider=self.name,
            )

    sarvam = FakeProvider("sarvam", "sarvam-105b-conversations", "From Sarvam")
    groq = FakeProvider("groq", "groq-test-model", "From Groq")
    settings = Settings(app_env="test", sakhie_mock_mode=True, main_brain="sarvam", fallback="groq")
    router = RoutedChatProvider(settings=settings, providers={"sarvam": sarvam, "groq": groq})

    with caplog.at_level(logging.INFO, logger="sakhie.chat.router"):
        result = asyncio.run(router.generate_reply("Hi", "en-IN"))

    assert result.provider == "sarvam"
    assert result.fallback_used is False
    assert result.latency_ms is not None and result.latency_ms >= 0
    assert sarvam.calls == 1
    assert groq.calls == 0
    assert any("provider=sarvam" in rec.message and "latency_ms=" in rec.message for rec in caplog.records)


@pytest.mark.parametrize(
    "error_code,status_code",
    [
        ("sarvam_timeout", status.HTTP_504_GATEWAY_TIMEOUT),
        ("sarvam_rate_limited", status.HTTP_429_TOO_MANY_REQUESTS),
        ("sarvam_provider_error", status.HTTP_502_BAD_GATEWAY),
        ("sarvam_auth_error", status.HTTP_502_BAD_GATEWAY),  # Broken Sarvam key
    ],
)
def test_router_falls_back_to_groq_on_timeout_429_500_or_broken_key(error_code: str, status_code: int):
    class FailingSarvam:
        async def generate_reply(self, *args, **kwargs) -> ChatResult:
            raise AppError(code=error_code, message="boom", status_code=status_code)

    class OkGroq:
        async def generate_reply(self, *args, **kwargs) -> ChatResult:
            return ChatResult(
                reply_text="Amma, I am here to help you.",
                request_id="groq-fb-1",
                model="groq-fallback-model",
                provider="groq",
            )

    settings = Settings(app_env="test", sakhie_mock_mode=True, main_brain="sarvam", fallback="groq")
    router = RoutedChatProvider(
        settings=settings,
        providers={"sarvam": FailingSarvam(), "groq": OkGroq()},
    )
    result = asyncio.run(
        router.generate_reply(
            "Hello",
            "en-IN",
            already_spoken_prefix="Amma,",
        )
    )

    assert result.provider == "groq"
    assert result.fallback_used is True
    # Already spoken prefix must not be repeated after fallback
    assert result.reply_text == "I am here to help you."


def test_broken_sarvam_key_http_401_triggers_real_sarvam_to_groq_fallback():
    def sarvam_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid api key"})

    def groq_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "groq-ok",
                "model": "groq-live-model",
                "choices": [{"message": {"role": "assistant", "content": "Fallback reply from Groq."}}],
            },
        )

    settings = Settings(
        app_env="test",
        sakhie_mock_mode=False,
        sarvam_api_key="intentionally-broken-key",
        groq_api_key="gsk-valid-test-key",
        groq_model="groq-live-model",
        main_brain="sarvam",
        fallback="groq",
    )
    sarvam_http = SarvamHttpClient(
        settings=settings,
        client=httpx.AsyncClient(
            base_url=settings.sarvam_base_url,
            transport=httpx.MockTransport(sarvam_handler),
        ),
        backoff_base_seconds=0.0,
    )
    groq_client = httpx.AsyncClient(
        base_url=settings.groq_base_url,
        transport=httpx.MockTransport(groq_handler),
    )
    router = RoutedChatProvider(
        settings=settings,
        providers={
            "sarvam": SarvamChatProvider(http_client=sarvam_http, settings=settings),
            "groq": GroqChatProvider(settings=settings, client=groq_client),
        },
    )

    result = asyncio.run(router.generate_reply("How are you?", "en-IN"))
    asyncio.run(sarvam_http.aclose())
    asyncio.run(groq_client.aclose())

    assert result.provider == "groq"
    assert result.fallback_used is True
    assert result.reply_text == "Fallback reply from Groq."


def test_action_guard_and_prefix_stripper():
    guard = TurnActionGuard()
    assert guard.try_mark_executed("call:son") is True
    assert guard.try_mark_executed("call:son") is False
    assert strip_already_spoken_prefix("Sure Amma, calling now.", "Sure Amma") == "calling now."
