"""Dedicated structured tool-selection prompt and validator.

Separates JSON tool-selection reasoning from Sakhie's warm spoken-audio prompt
so natural conversation never interferes with structured action proposals.

Security boundary:
- The LLM only PROPOSES an action.
- Backend validates schema, consent, confirmation, permissions, and idempotency.
- The model must never claim an action already executed.
"""

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

AllowedTool = Literal[
    "play_song",
    "pause_music",
    "next_song",
    "volume_up",
    "call_son",
    "request_help",
    "cancel",
    "find_ride",
    "payment_review",
    "reminder_ack",
    "check_messages",
    "switch_language",
    "none",
]

ProposalStatus = Literal[
    "ready_for_validation",
    "needs_clarification",
    "needs_confirmation",
    "refused_safety",
    "no_tool",
]

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_JSON_OBJECT_RE = re.compile(r"(\{.*\})", re.DOTALL)


class ToolSelectionProposal(BaseModel):
    """Strict schema returned by the tool-selection reasoning step."""

    tool: AllowedTool
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: ProposalStatus
    reason: str = Field(default="", max_length=200)


def build_tool_selection_system_prompt() -> str:
    """Dedicated JSON-only system prompt for tool/action proposal."""
    return (
        "You are Sakhie's structured tool-selection engine. "
        "Output ONLY a single valid JSON object. Do NOT include prose, greetings, or markdown.\n"
        "Required JSON schema:\n"
        '{"tool": "<one allowed tool>", "arguments": {<key: value>}, '
        '"status": "<one status>", "reason": "<short reason>"}\n\n'
        "Allowed values for tool:\n"
        "- play_song (args: query)\n"
        "- pause_music (args: {})\n"
        "- next_song (args: {})\n"
        "- volume_up (args: {})\n"
        "- call_son (args: {})\n"
        "- request_help (args: {urgent: bool})\n"
        "- cancel (args: {})\n"
        "- find_ride (args: destination)\n"
        "- payment_review (args: description)\n"
        "- reminder_ack (args: {})\n"
        "- check_messages (args: {})\n"
        "- switch_language (args: language_code in hi-IN, kn-IN, en-IN)\n"
        "- none (args: {})\n\n"
        "Allowed values for status:\n"
        "- ready_for_validation\n"
        "- needs_clarification\n"
        "- needs_confirmation\n"
        "- refused_safety\n"
        "- no_tool\n\n"
        "Mandatory rules:\n"
        "1. Never claim an action has executed.\n"
        "2. For call_son and find_ride, set status='needs_confirmation' unless already confirmed.\n"
        "3. For payment or bill-pay requests, use tool='payment_review' and status='refused_safety'. Never execute payments.\n"
        "4. For negations like 'do not call anyone', use tool='cancel' and status='no_tool'.\n"
        "5. If the request is ambiguous (e.g. missing destination for a ride), use status='needs_clarification'.\n"
        "6. Output JSON ONLY."
    )


def parse_tool_proposal(raw_text: str) -> tuple[ToolSelectionProposal | None, str | None]:
    """Parse and validate a raw model string into a ToolSelectionProposal.

    Returns (proposal, None) on success or (None, error_reason) on invalid JSON/schema.
    """
    text = raw_text.strip()
    if not text:
        return None, "empty_response"

    candidate = text
    fenced = _JSON_FENCE_RE.search(text)
    if fenced:
        candidate = fenced.group(1).strip()
    elif not text.startswith("{"):
        match = _JSON_OBJECT_RE.search(text)
        if not match:
            return None, "no_json_object"
        candidate = match.group(1).strip()

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        return None, "invalid_json"

    if not isinstance(parsed, dict):
        return None, "json_not_object"

    try:
        return ToolSelectionProposal.model_validate(parsed), None
    except ValidationError as exc:
        return None, f"schema_error:{exc.error_count()}"
