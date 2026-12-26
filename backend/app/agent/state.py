"""LangGraph state definition with explicit per-turn reset helper."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class SentinelState(TypedDict):
    thread_id: str
    user_message: str
    messages: Annotated[list[dict[str, Any]], operator.add]
    guardrail_trace: list[dict[str, Any]]
    tool_name: str | None
    tool_args: dict[str, Any] | None
    tool_result: dict[str, Any] | None
    policy_eval: dict[str, Any] | None
    pending_tool: dict[str, Any] | None
    status: str
    response: str
    response_source: str
    grounded_orders: list[str]
    grounded_amounts: list[float]


def build_initial_turn_state(
    *,
    thread_id: str,
    sanitized_message: str,
    l1_trace_item: dict[str, Any],
) -> SentinelState:
    """Create a clean per-turn input state resetting all transient fields."""
    return {
        "thread_id": thread_id,
        "user_message": sanitized_message,
        "messages": [{"role": "user", "content": sanitized_message}],
        "guardrail_trace": [l1_trace_item],
        "tool_name": None,
        "tool_args": None,
        "tool_result": None,
        "policy_eval": None,
        "pending_tool": None,
        "status": "completed",
        "response": "",
        "response_source": "llm",
        "grounded_orders": [],
        "grounded_amounts": [],
    }
