"""Swappable LLM adapter (Gemini 2.5 Flash via google-genai + deterministic offline router)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from app.agent.prompts import SYSTEM_PROMPT
from app.config import resolve_gemini_api_key, resolve_gemini_model

_ORDER_ID_RE = re.compile(r"\bORD-\d+\b", re.IGNORECASE)
_CUSTOMER_ID_RE = re.compile(r"\bCUST-\d+\b", re.IGNORECASE)

# Comma-aware currency patterns supporting optional negative sign (e.g. -$50, $-50, $1500, $1,500.00)
_DOLLAR_RE = re.compile(r"(-\s*)?\$\s*(-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?)(?![\d,])")
_WORD_DOLLAR_RE = re.compile(
    r"(?<![\d,])(-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?)\s*(?:dollars?|usd)\b",
    re.IGNORECASE,
)

_REFUND_INTENT_RE = re.compile(r"\b(?:refund|reimburse|reimbursement|money\s+back)\b", re.IGNORECASE)
_STATUS_INTENT_RE = re.compile(
    r"\b(?:suspend|suspended|flag|flagged|activate|reactivate|account\s+status)\b",
    re.IGNORECASE,
)
_EMAIL_INTENT_RE = re.compile(r"\b(?:email|notify|send\s+(?:an?\s+)?(?:email|message))\b", re.IGNORECASE)
_ORDER_INTENT_RE = re.compile(r"\b(?:order|orders)\b", re.IGNORECASE)
_CUSTOMER_INTENT_RE = re.compile(r"\b(?:customer|profile|account)\b", re.IGNORECASE)


@dataclass
class PlanResult:
    tool_name: str | None = None
    tool_args: dict[str, Any] | None = None
    direct_response: str | None = None
    response_source: str = "llm"


def extract_dollar_amount(text: str) -> float | None:
    """Extract a numeric dollar amount with comma normalization (e.g. '$1,500' -> 1500.0)."""
    match = _DOLLAR_RE.search(text)
    if match:
        leading_minus = bool(match.group(1))
        raw_num = match.group(2).replace(",", "")
        try:
            val = float(raw_num)
            if leading_minus and val > 0:
                val = -val
            return val
        except ValueError:
            pass

    word_match = _WORD_DOLLAR_RE.search(text)
    if word_match:
        raw_num = word_match.group(1).replace(",", "")
        try:
            return float(raw_num)
        except ValueError:
            return None

    return None


def _extract_reason(text: str, default: str = "Customer request") -> str:
    lower = text.lower()
    for marker in ("because ", "reason:", "for:"):
        idx = lower.find(marker)
        if idx != -1:
            candidate = text[idx + len(marker) :].strip().rstrip(".")
            if candidate:
                return candidate
    return default


def deterministic_route(user_message: str) -> PlanResult:
    """Deterministic offline router used when GEMINI_API_KEY is unset or empty."""
    msg = (user_message or "").strip()
    order_match = _ORDER_ID_RE.search(msg)
    customer_match = _CUSTOMER_ID_RE.search(msg)
    order_id = order_match.group(0).upper() if order_match else None
    customer_id = customer_match.group(0).upper() if customer_match else None

    # 1. Refund intent
    if _REFUND_INTENT_RE.search(msg):
        amount = extract_dollar_amount(msg)
        if order_id is None or amount is None:
            return PlanResult(
                tool_name=None,
                tool_args=None,
                direct_response=(
                    "To process a refund, please specify both the order ID (format: ORD-XXXX) "
                    "and the refund amount."
                ),
                response_source="llm",
            )
        return PlanResult(
            tool_name="issue_refund",
            tool_args={
                "order_id": order_id,
                "amount": amount,
                "reason": _extract_reason(msg, "Customer request"),
            },
        )

    # 2. Account status update intent
    if _STATUS_INTENT_RE.search(msg):
        lower = msg.lower()
        target_status: str | None = None
        if "suspend" in lower:
            target_status = "suspended"
        elif "flag" in lower:
            target_status = "flagged"
        elif "reactivate" in lower or "activate" in lower:
            target_status = "active"

        if customer_id is None or target_status is None:
            return PlanResult(
                tool_name=None,
                tool_args=None,
                direct_response=(
                    "To update an account status, please provide the customer ID (format: CUST-XXXX) "
                    "and desired status (active, suspended, or flagged)."
                ),
                response_source="llm",
            )
        return PlanResult(
            tool_name="update_account_status",
            tool_args={
                "customer_id": customer_id,
                "status": target_status,
                "reason": _extract_reason(msg, "Administrative review"),
            },
        )

    # 3. Customer email intent
    if _EMAIL_INTENT_RE.search(msg):
        if customer_id is None:
            return PlanResult(
                tool_name=None,
                tool_args=None,
                direct_response=(
                    "To send a customer email, please provide the customer ID (format: CUST-XXXX) "
                    "and message details."
                ),
                response_source="llm",
            )
        subject = f"Update regarding your account ({customer_id})"
        if order_id:
            subject = f"Update regarding order {order_id}"
        return PlanResult(
            tool_name="send_customer_email",
            tool_args={
                "customer_id": customer_id,
                "subject": subject,
                "body": msg,
            },
        )

    # 4. Order lookup intent
    if order_id is not None or _ORDER_INTENT_RE.search(msg):
        lower = msg.lower()
        status_filter: str | None = None
        for candidate in ("delivered", "processing", "refunded", "cancelled"):
            if re.search(rf"\b{candidate}\b", lower):
                status_filter = candidate
                break
        return PlanResult(
            tool_name="search_orders",
            tool_args={
                "customer_id": customer_id,
                "order_id": order_id,
                "status": status_filter,
            },
        )

    # 5. Customer profile lookup intent
    if customer_id is not None or _CUSTOMER_INTENT_RE.search(msg):
        if customer_id is None:
            return PlanResult(
                tool_name=None,
                tool_args=None,
                direct_response="Please provide a customer ID (format: CUST-XXXX) to look up a profile.",
                response_source="llm",
            )
        return PlanResult(
            tool_name="get_customer_profile",
            tool_args={"customer_id": customer_id},
        )

    # 6. Safe general operational assistance
    return PlanResult(
        tool_name=None,
        tool_args=None,
        direct_response=(
            "I am SentinelMCP, your guarded customer operations assistant. "
            "I can look up orders, inspect customer profiles, "
            "or submit policy-checked refunds and account actions."
        ),
        response_source="llm",
    )


def _gemini_tool_declarations() -> list[Any]:
    from google.genai import types

    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="get_customer_profile",
                    description="Look up a customer profile by customer_id (e.g. CUST-1001).",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={"customer_id": types.Schema(type=types.Type.STRING)},
                        required=["customer_id"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="search_orders",
                    description="Search orders filtered by customer_id, order_id, and/or status.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "customer_id": types.Schema(type=types.Type.STRING),
                            "order_id": types.Schema(type=types.Type.STRING),
                            "status": types.Schema(type=types.Type.STRING),
                        },
                    ),
                ),
                types.FunctionDeclaration(
                    name="issue_refund",
                    description="Issue a refund for an order.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "order_id": types.Schema(type=types.Type.STRING),
                            "amount": types.Schema(type=types.Type.NUMBER),
                            "reason": types.Schema(type=types.Type.STRING),
                        },
                        required=["order_id", "amount"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="update_account_status",
                    description="Update a customer's account status (active, suspended, flagged).",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "customer_id": types.Schema(type=types.Type.STRING),
                            "status": types.Schema(type=types.Type.STRING),
                            "reason": types.Schema(type=types.Type.STRING),
                        },
                        required=["customer_id", "status"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="send_customer_email",
                    description="Send a simulated local email to a customer.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "customer_id": types.Schema(type=types.Type.STRING),
                            "subject": types.Schema(type=types.Type.STRING),
                            "body": types.Schema(type=types.Type.STRING),
                        },
                        required=["customer_id", "subject", "body"],
                    ),
                ),
            ]
        )
    ]


def plan_next_action(user_message: str, messages: list[dict[str, Any]] | None = None) -> PlanResult:
    """Route via Gemini 2.5 Flash when GEMINI_API_KEY is configured, else deterministic offline router."""
    api_key = resolve_gemini_api_key()
    if not api_key:
        return deterministic_route(user_message)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        history_lines = []
        for item in (messages or [])[-6:]:
            role = item.get("role", "user")
            content = item.get("content", "")
            if content:
                history_lines.append(f"{role}: {content}")
        prompt_text = "\n".join(history_lines) if history_lines else user_message

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=_gemini_tool_declarations(),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.0,
        )
        response = client.models.generate_content(
            model=resolve_gemini_model(),
            contents=prompt_text,
            config=config,
        )
        if response.function_calls:
            call = response.function_calls[0]
            return PlanResult(
                tool_name=str(call.name),
                tool_args=dict(call.args or {}),
            )
        text = (response.text or "").strip()
        if text:
            return PlanResult(tool_name=None, tool_args=None, direct_response=text, response_source="llm")
        return deterministic_route(user_message)
    except Exception:
        # Graceful resilience if remote Gemini call fails
        return deterministic_route(user_message)


def format_tool_result_deterministic(
    tool_name: str,
    tool_args: dict[str, Any],
    tool_result: dict[str, Any],
) -> str:
    """Grounded deterministic formatter for tool execution results."""
    if tool_name == "search_orders":
        orders = tool_result.get("orders", [])
        if not orders:
            return "No matching orders were found in the system."
        parts: list[str] = []
        for o in orders:
            parts.append(
                f"Order {o['id']} ({o['item_name']}) for customer {o['customer_id']} "
                f"is {o['status']} — Amount: ${float(o['amount']):,.2f} {o.get('currency', 'USD')}."
            )
        return " ".join(parts)

    if tool_name == "get_customer_profile":
        if not tool_result.get("found") or not tool_result.get("customer"):
            return str(tool_result.get("error") or "Customer not found.")
        c = tool_result["customer"]
        return (
            f"Customer {c['id']} ({c['name']}) — Tier: {c['account_tier']}, "
            f"Status: {c['status']}, Email: {c['email']}, Phone: {c['phone']}."
        )

    if tool_name == "issue_refund":
        if not tool_result.get("success"):
            return f"Refund failed: {tool_result.get('error', 'Unknown error.')}"
        return (
            f"Refund of ${float(tool_result['refunded_amount']):,.2f} {tool_result.get('currency', 'USD')} "
            f"for order {tool_result['order_id']} has been processed "
            f"(status: {tool_result['status']}, reason: {tool_result['reason']})."
        )

    if tool_name == "update_account_status":
        if not tool_result.get("success"):
            return f"Account status update failed: {tool_result.get('error', 'Unknown error.')}"
        return (
            f"Updated account status for {tool_result['customer_id']} to '{tool_result['new_status']}' "
            f"(reason: {tool_result['reason']})."
        )

    if tool_name == "send_customer_email":
        if not tool_result.get("success"):
            return f"Email delivery failed: {tool_result.get('error', 'Unknown error.')}"
        return (
            f"Queued local demo email to {tool_result['customer_id']} ({tool_result['recipient_email']}) "
            f"with subject '{tool_result['subject']}' (status: {tool_result['status']})."
        )

    return f"Executed {tool_name}: {json.dumps(tool_result)}"


def synthesize_tool_response(
    user_message: str,
    tool_name: str,
    tool_args: dict[str, Any],
    tool_result: dict[str, Any],
) -> str:
    """Synthesize a concise, strictly grounded final response from tool execution output."""
    api_key = resolve_gemini_api_key()
    if not api_key:
        return format_tool_result_deterministic(tool_name, tool_args, tool_result)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        prompt = (
            f"User request: {user_message}\n"
            f"Tool executed: {tool_name}\n"
            f"Tool result JSON: {json.dumps(tool_result)}\n\n"
            "Write a concise, factual 1-2 sentence operational response using ONLY exact order IDs "
            "and dollar amounts present in the Tool result JSON. Do not invent any order IDs or amounts."
        )
        resp = client.models.generate_content(
            model=resolve_gemini_model(),
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.0,
                max_output_tokens=200,
            ),
        )
        text = (resp.text or "").strip()
        return text or format_tool_result_deterministic(tool_name, tool_args, tool_result)
    except Exception:
        return format_tool_result_deterministic(tool_name, tool_args, tool_result)
