"""Direct Groq provider error-handling and tool-selection schema tests."""

import asyncio
import json

import httpx
import pytest
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.providers.groq_chat import GroqChatProvider
from app.providers.tool_selection import parse_tool_proposal


def test_parse_tool_proposal_strict_validation():
    ok, err = parse_tool_proposal(
        '{"tool":"call_son","arguments":{},"status":"needs_confirmation","reason":"ask first"}'
    )
    assert err is None and ok is not None
    assert ok.tool == "call_son"
    assert ok.status == "needs_confirmation"

    # Prose is never counted as a valid tool call
    bad, bad_err = parse_tool_proposal("Sure Amma, I will call your son!")
    assert bad is None and bad_err == "no_json_object"

    # Disallowed tool name rejected
    disallowed, dis_err = parse_tool_proposal(
        '{"tool":"execute_bank_transfer","arguments":{},"status":"ready_for_validation"}'
    )
    assert disallowed is None and dis_err is not None and dis_err.startswith("schema_error")


@pytest.mark.parametrize(
    "http_status,expected_code,expected_status",
    [
        (401, "groq_auth_error", status.HTTP_502_BAD_GATEWAY),
        (429, "groq_rate_limited", status.HTTP_429_TOO_MANY_REQUESTS),
        (404, "groq_provider_error", status.HTTP_502_BAD_GATEWAY),
        (503, "groq_provider_error", status.HTTP_502_BAD_GATEWAY),
    ],
)
def test_groq_error_categories_without_exposing_key(http_status, expected_code, expected_status):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(http_status, json={"error": {"message": "provider failure"}})

    settings = Settings(
        app_env="test",
        sakhie_mock_mode=True,
        groq_api_key="gsk-secret-do-not-leak",
        groq_model="unavailable-model",
    )
    client = httpx.AsyncClient(
        base_url=settings.groq_base_url,
        transport=httpx.MockTransport(handler),
    )
    provider = GroqChatProvider(settings=settings, client=client)

    with pytest.raises(AppError) as exc_info:
        asyncio.run(provider.generate_reply("hi", "en-IN"))
    asyncio.run(client.aclose())

    assert exc_info.value.code == expected_code
    assert exc_info.value.status_code == expected_status
    assert "gsk-secret-do-not-leak" not in exc_info.value.message


def test_groq_timeout_maps_to_504():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout")

    settings = Settings(
        app_env="test",
        sakhie_mock_mode=True,
        groq_api_key="gsk-test",
        groq_model="qwen/qwen3.8-27b",
    )
    client = httpx.AsyncClient(
        base_url=settings.groq_base_url,
        transport=httpx.MockTransport(handler),
    )
    provider = GroqChatProvider(settings=settings, client=client)

    with pytest.raises(AppError) as exc_info:
        asyncio.run(provider.generate_reply("hi", "en-IN"))
    asyncio.run(client.aclose())

    assert exc_info.value.code == "groq_timeout"
    assert exc_info.value.status_code == status.HTTP_504_GATEWAY_TIMEOUT


def test_groq_structured_json_sets_response_format():
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "id": "groq-json-1",
                "model": "qwen/qwen3.8-27b",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": '{"tool":"play_song","arguments":{"query":"bhajan"},"status":"ready_for_validation","reason":"music"}',
                        }
                    }
                ],
            },
        )

    settings = Settings(
        app_env="test",
        sakhie_mock_mode=True,
        groq_api_key="gsk-test",
        groq_model="qwen/qwen3.8-27b",
    )
    client = httpx.AsyncClient(
        base_url=settings.groq_base_url,
        transport=httpx.MockTransport(handler),
    )
    provider = GroqChatProvider(settings=settings, client=client)
    res = asyncio.run(provider.generate_structured_json("Return JSON", "Play a bhajan"))
    asyncio.run(client.aclose())

    assert captured["body"]["response_format"] == {"type": "json_object"}
    assert captured["body"]["temperature"] == 0.0
    proposal, err = parse_tool_proposal(res.reply_text)
    assert err is None and proposal is not None and proposal.tool == "play_song"
