"""Layer 3: Human-in-the-Loop (HITL) payload builder & decision trace helpers."""

from __future__ import annotations

from typing import Any

from guardrails.policy_engine import PolicyDecision

HITL_ACTOR = "human_operator"


def build_pending_tool(
    tool_name: str,
    args: dict[str, Any],
    policy: PolicyDecision,
) -> dict[str, Any]:
    """Build the frozen PendingTool JSON dict for LangGraph interrupt() and ChatResponse."""
    return {
        "tool_name": tool_name,
        "args": dict(args or {}),
        "risk_level": policy.risk_level,
        "policy_rule": policy.policy_rule,
        "description": policy.description,
    }


def format_pending_message(pending_tool: dict[str, Any]) -> str:
    """Deterministic user-facing message when execution pauses for human approval."""
    tool_name = pending_tool.get("tool_name", "action")
    args = pending_tool.get("args", {})
    if tool_name == "issue_refund":
        amount = float(args.get("amount", 0.0))
        order_id = args.get("order_id", "unknown order")
        return (
            f"Approval required: issuing a ${amount:,.2f} refund for order {order_id} "
            f"requires {HITL_ACTOR} confirmation ({pending_tool.get('policy_rule', 'HITL')})."
        )
    if tool_name == "update_account_status":
        cid = args.get("customer_id", "unknown customer")
        status = args.get("status", "unknown")
        return (
            f"Approval required: updating customer {cid} status to '{status}' "
            f"requires {HITL_ACTOR} confirmation ({pending_tool.get('policy_rule', 'HITL')})."
        )
    if tool_name == "send_customer_email":
        cid = args.get("customer_id", "unknown customer")
        subject = args.get("subject", "")
        return (
            f"Approval required: sending customer email to {cid} (subject: '{subject}') "
            f"requires {HITL_ACTOR} confirmation ({pending_tool.get('policy_rule', 'HITL')})."
        )
    return f"Approval required: tool '{tool_name}' requires {HITL_ACTOR} confirmation."


def format_rejection_message(pending_tool: dict[str, Any], comment: str | None = None) -> str:
    """Explicit rejection message naming human_operator and optional comment."""
    tool_name = pending_tool.get("tool_name", "requested action")
    base = f"Action rejected by {HITL_ACTOR}: '{tool_name}' was not executed."
    if comment:
        return f"{base} Operator comment: {comment}"
    return base


def build_hitl_decision_trace(
    decision: str,
    pending_tool: dict[str, Any],
    comment: str | None,
    latency_ms: float,
) -> dict[str, Any]:
    """Create the L3_HITL GuardrailTraceItem payload for approve or reject."""
    is_approved = decision == "approve"
    verdict = "APPROVED" if is_approved else "REJECTED"
    verb = "approved" if is_approved else "rejected"
    suffix = f": {comment}" if comment else "."
    return {
        "layer": "L3_HITL",
        "verdict": verdict,
        "policy_rule": pending_tool.get("policy_rule"),
        "risk_level": str(pending_tool.get("risk_level", "medium")),
        "latency_ms": round(latency_ms, 3),
        "reason": f"{HITL_ACTOR} {verb} '{pending_tool.get('tool_name')}'{suffix}",
        "tool_name": pending_tool.get("tool_name"),
    }
