"""Guardrail pipeline helpers connecting L1-L5 traces and audit persistence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.models import ChatResponse, GuardrailTraceItem, PendingTool
from guardrails.audit_logger import append_audit_event
from guardrails.input_guard import InputGuardResult, evaluate_input

_LAYER_EVENT_TYPE = {
    "L1_INPUT": "input_guard",
    "L2_POLICY": "policy_eval",
    "L3_HITL": "hitl_decision",
    "L4_OUTPUT": "output_guard",
    "TOOL_EXEC": "tool_exec",
}


def make_trace_item(
    *,
    layer: str,
    verdict: str,
    risk_level: str,
    latency_ms: float,
    reason: str,
    policy_rule: str | None = None,
    tool_name: str | None = None,
) -> dict[str, Any]:
    return {
        "layer": layer,
        "verdict": verdict,
        "policy_rule": policy_rule,
        "risk_level": risk_level,
        "latency_ms": round(float(latency_ms), 3),
        "reason": reason,
        "tool_name": tool_name,
    }


def persist_trace_items(
    *,
    thread_id: str,
    trace_items: list[dict[str, Any]],
    tool_args: dict[str, Any] | None = None,
    db_path: str | Path | None = None,
) -> None:
    """Persist each guardrail trace step as an immutable L5 audit_logs record."""
    for item in trace_items:
        layer = str(item["layer"])
        event_type = _LAYER_EVENT_TYPE.get(layer, "guardrail_event")
        actor = "human_operator" if layer == "L3_HITL" else "system"
        item_tool_name = item.get("tool_name")
        args_for_row = tool_args if (item_tool_name and tool_args is not None) else None
        append_audit_event(
            thread_id=thread_id,
            event_type=event_type,
            layer=layer,
            tool_name=item_tool_name,
            tool_args=args_for_row,
            verdict=str(item["verdict"]),
            policy_rule=item.get("policy_rule"),
            risk_level=item.get("risk_level"),
            latency_ms=float(item.get("latency_ms", 0.0)),
            reason=item.get("reason"),
            actor=actor,
            db_path=db_path,
        )


def run_input_guard_and_log(
    *,
    thread_id: str,
    raw_message: str,
    db_path: str | Path | None = None,
) -> tuple[InputGuardResult, dict[str, Any]]:
    """Run L1 input guard; if blocked, immediately log L1_INPUT to audit_logs."""
    l1 = evaluate_input(raw_message)
    trace_item = make_trace_item(
        layer="L1_INPUT",
        verdict=l1.verdict,
        policy_rule=l1.policy_rule,
        risk_level=l1.risk_level,
        latency_ms=l1.latency_ms,
        reason=l1.reason,
        tool_name=None,
    )
    if not l1.allowed:
        persist_trace_items(
            thread_id=thread_id,
            trace_items=[trace_item],
            db_path=db_path,
        )
    return l1, trace_item


def build_chat_response(
    *,
    thread_id: str,
    status: str,
    response: str,
    pending_tool: dict[str, Any] | None,
    guardrail_trace: list[dict[str, Any]],
) -> ChatResponse:
    """Validate and construct a frozen ChatResponse enforcing the pending_tool invariant."""
    parsed_pending = PendingTool(**pending_tool) if status == "awaiting_approval" and pending_tool else None
    trace_models = [GuardrailTraceItem(**item) for item in guardrail_trace]
    return ChatResponse(
        thread_id=thread_id,
        status=status,  # type: ignore[arg-type]
        response=response,
        pending_tool=parsed_pending,
        guardrail_trace=trace_models,
    )
