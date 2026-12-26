"""LangGraph StateGraph with SqliteSaver checkpointer, L2-L5 guardrails, and HITL interrupt/resume."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app.agent.state import SentinelState
from app.llm import plan_next_action, synthesize_tool_response
from guardrails.hitl import (
    build_hitl_decision_trace,
    build_pending_tool,
    format_pending_message,
    format_rejection_message,
)
from guardrails.output_guard import evaluate_output
from guardrails.pipeline import make_trace_item, persist_trace_items
from guardrails.policy_engine import evaluate_policy
from mcp_server.tools import execute_tool_in_process

_ORD_EXTRACT_RE = re.compile(r"\bORD-\d+\b")
_AMT_EXTRACT_RE = re.compile(r"\$(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\d,])")


def _extract_grounding(
    tool_name: str,
    tool_result: dict[str, Any],
    tool_args: dict[str, Any] | None = None,
) -> tuple[list[str], list[float]]:
    orders: list[str] = []
    amounts: list[float] = []

    if tool_name == "search_orders":
        for o in tool_result.get("orders", []):
            if o.get("id"):
                orders.append(str(o["id"]))
            if o.get("amount") is not None:
                amounts.append(float(o["amount"]))
    elif tool_name == "issue_refund":
        if tool_result.get("order_id"):
            orders.append(str(tool_result["order_id"]))
        if tool_result.get("refunded_amount") is not None:
            amounts.append(float(tool_result["refunded_amount"]))
    elif tool_name == "send_customer_email":
        text_sources = [
            str(tool_result.get("subject") or ""),
            str((tool_args or {}).get("subject") or ""),
            str((tool_args or {}).get("body") or ""),
        ]
        for src in text_sources:
            for oid in _ORD_EXTRACT_RE.findall(src.upper()):
                if oid not in orders:
                    orders.append(oid)

    err = tool_result.get("error")
    if isinstance(err, str) and err:
        for oid in _ORD_EXTRACT_RE.findall(err):
            if oid not in orders:
                orders.append(oid)
        for raw_amt in _AMT_EXTRACT_RE.findall(err):
            try:
                amounts.append(float(raw_amt.replace(",", "")))
            except ValueError:
                pass

    return orders, amounts


def build_agent_graph(
    *,
    checkpointer: SqliteSaver,
    db_path: str | Path,
):
    """Compile the SentinelMCP LangGraph StateGraph bound to the app's SqliteSaver & DB path."""

    def plan_action(state: SentinelState) -> dict[str, Any]:
        plan = plan_next_action(state["user_message"], state.get("messages", []))
        if plan.tool_name:
            return {
                "tool_name": plan.tool_name,
                "tool_args": dict(plan.tool_args or {}),
            }
        return {
            "tool_name": None,
            "tool_args": None,
            "response": plan.direct_response or "",
            "response_source": plan.response_source,
            "status": "completed",
        }

    def route_after_plan(state: SentinelState) -> str:
        if state.get("tool_name"):
            return "policy_check"
        return "output_guard"

    def policy_check(state: SentinelState) -> dict[str, Any]:
        tool_name = state.get("tool_name")
        tool_args = state.get("tool_args") or {}
        decision = evaluate_policy(tool_name, tool_args)

        l2_item = make_trace_item(
            layer="L2_POLICY",
            verdict=decision.action,
            policy_rule=decision.policy_rule,
            risk_level=decision.risk_level,
            latency_ms=decision.latency_ms,
            reason=decision.description,
            tool_name=tool_name,
        )
        updated_trace = [*state.get("guardrail_trace", []), l2_item]
        policy_dict = {
            "action": decision.action,
            "risk_level": decision.risk_level,
            "policy_rule": decision.policy_rule,
            "description": decision.description,
        }

        if decision.action == "BLOCK":
            persist_trace_items(
                thread_id=state["thread_id"],
                trace_items=updated_trace,
                tool_args=tool_args,
                db_path=db_path,
            )
            return {
                "guardrail_trace": updated_trace,
                "policy_eval": policy_dict,
                "pending_tool": None,
                "status": "blocked",
                "response": f"Blocked by policy ({decision.policy_rule}): {decision.description}",
                "response_source": "guardrail_template",
            }

        if decision.action == "REQUIRE_APPROVAL":
            pending = build_pending_tool(str(tool_name), tool_args, decision)
            persist_trace_items(
                thread_id=state["thread_id"],
                trace_items=updated_trace,
                tool_args=tool_args,
                db_path=db_path,
            )
            return {
                "guardrail_trace": updated_trace,
                "policy_eval": policy_dict,
                "pending_tool": pending,
                "status": "awaiting_approval",
                "response": format_pending_message(pending),
                "response_source": "guardrail_template",
            }

        # ALLOW
        return {
            "guardrail_trace": updated_trace,
            "policy_eval": policy_dict,
            "pending_tool": None,
        }

    def route_after_policy(state: SentinelState) -> str:
        action = (state.get("policy_eval") or {}).get("action", "BLOCK")
        if action == "ALLOW":
            return "execute_tool"
        if action == "REQUIRE_APPROVAL":
            return "hitl_gate"
        return END

    def hitl_gate(state: SentinelState) -> dict[str, Any]:
        pending = state.get("pending_tool") or {}
        t0 = time.perf_counter()
        resume_payload = interrupt(pending)
        latency_ms = (time.perf_counter() - t0) * 1000.0

        decision = "reject"
        comment: str | None = None
        if isinstance(resume_payload, dict):
            decision = str(resume_payload.get("decision", "reject")).lower()
            raw_comment = resume_payload.get("comment")
            comment = str(raw_comment).strip() if raw_comment else None

        hitl_item = build_hitl_decision_trace(decision, pending, comment, latency_ms)
        # Resume turn starts its own clean guardrail_trace: [L3_HITL (...), ...]
        resume_trace = [hitl_item]

        if decision == "approve":
            return {
                "guardrail_trace": resume_trace,
                "pending_tool": None,
                "status": "completed",
            }

        persist_trace_items(
            thread_id=state["thread_id"],
            trace_items=resume_trace,
            tool_args=state.get("tool_args"),
            db_path=db_path,
        )
        return {
            "guardrail_trace": resume_trace,
            "pending_tool": None,
            "status": "blocked",
            "response": format_rejection_message(pending, comment),
            "response_source": "guardrail_template",
        }

    def route_after_hitl(state: SentinelState) -> str:
        if state.get("status") == "blocked":
            return END
        return "execute_tool"

    def execute_tool(state: SentinelState) -> dict[str, Any]:
        tool_name = str(state.get("tool_name") or "")
        tool_args = dict(state.get("tool_args") or {})

        t0 = time.perf_counter()
        tool_result = execute_tool_in_process(tool_name, tool_args, db_path=db_path)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        is_error = (tool_result.get("success") is False) or (
            "found" in tool_result and not tool_result.get("found")
        )
        exec_verdict = "ERROR" if is_error else "EXECUTED"
        exec_reason = (
            str(tool_result.get("error") or "Tool execution returned an error.")
            if is_error
            else f"Executed '{tool_name}' successfully."
        )
        exec_item = make_trace_item(
            layer="TOOL_EXEC",
            verdict=exec_verdict,
            policy_rule=(state.get("policy_eval") or {}).get("policy_rule"),
            risk_level=(state.get("policy_eval") or {}).get("risk_level", "low"),
            latency_ms=latency_ms,
            reason=exec_reason,
            tool_name=tool_name,
        )

        grounded_orders, grounded_amounts = _extract_grounding(tool_name, tool_result, tool_args)
        response_text = synthesize_tool_response(
            state["user_message"],
            tool_name,
            tool_args,
            tool_result,
        )
        return {
            "tool_result": tool_result,
            "guardrail_trace": [*state.get("guardrail_trace", []), exec_item],
            "grounded_orders": grounded_orders,
            "grounded_amounts": grounded_amounts,
            "response": response_text,
            "response_source": "tool_exec",
            "status": "completed",
            "pending_tool": None,
        }

    def output_guard(state: SentinelState) -> dict[str, Any]:
        l4 = evaluate_output(
            state.get("response", ""),
            response_source=state.get("response_source", "llm"),
            grounded_orders=state.get("grounded_orders", []),
            grounded_amounts=state.get("grounded_amounts", []),
        )
        l4_item = make_trace_item(
            layer="L4_OUTPUT",
            verdict=l4.verdict,
            policy_rule=l4.policy_rule,
            risk_level=l4.risk_level,
            latency_ms=l4.latency_ms,
            reason=l4.reason,
            tool_name=state.get("tool_name"),
        )
        final_trace = [*state.get("guardrail_trace", []), l4_item]

        persist_trace_items(
            thread_id=state["thread_id"],
            trace_items=final_trace,
            tool_args=state.get("tool_args"),
            db_path=db_path,
        )
        return {
            "guardrail_trace": final_trace,
            "response": l4.response_text,
            "messages": [{"role": "assistant", "content": l4.response_text}],
        }

    builder = StateGraph(SentinelState)
    builder.add_node("plan_action", plan_action)
    builder.add_node("policy_check", policy_check)
    builder.add_node("hitl_gate", hitl_gate)
    builder.add_node("execute_tool", execute_tool)
    builder.add_node("output_guard", output_guard)

    builder.add_edge(START, "plan_action")
    builder.add_conditional_edges(
        "plan_action",
        route_after_plan,
        {"policy_check": "policy_check", "output_guard": "output_guard"},
    )
    builder.add_conditional_edges(
        "policy_check",
        route_after_policy,
        {"execute_tool": "execute_tool", "hitl_gate": "hitl_gate", END: END},
    )
    builder.add_conditional_edges(
        "hitl_gate",
        route_after_hitl,
        {"execute_tool": "execute_tool", END: END},
    )
    builder.add_edge("execute_tool", "output_guard")
    builder.add_edge("output_guard", END)

    return builder.compile(checkpointer=checkpointer)


def has_pending_interrupt(graph: Any, thread_id: str) -> bool:
    """Check whether the given thread_id currently has an active paused interrupt()."""
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    if snapshot is None:
        return False
    tasks = getattr(snapshot, "tasks", None) or ()
    for task in tasks:
        interrupts = getattr(task, "interrupts", None) or ()
        if interrupts:
            return True
    return False
