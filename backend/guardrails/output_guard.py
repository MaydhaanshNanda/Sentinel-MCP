"""Layer 4: Output Guardrail — PII masking and tool-grounded ID/amount verification."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Iterable

from guardrails.input_guard import redact_pii

_ORDER_ID_RE = re.compile(r"\bORD-\d+\b")
_DOLLAR_AMOUNT_RE = re.compile(r"\$(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\d,])")

VERIFICATION_NOTICE = (
    "\n\n[Verification Notice: Please verify referenced order IDs and amounts against official order records.]"
)


@dataclass
class OutputGuardResult:
    response_text: str
    verdict: str  # "PASS" or "FLAGGED"
    risk_level: str
    policy_rule: str | None
    reason: str
    pii_masked_count: int
    ungrounded_orders: list[str]
    ungrounded_amounts: list[float]
    latency_ms: float

    @property
    def text(self) -> str:
        return self.response_text

    @property
    def sanitized_text(self) -> str:
        return self.response_text


def _parse_dollar_amounts(text: str) -> list[float]:
    parsed: list[float] = []
    for match in _DOLLAR_AMOUNT_RE.finditer(text):
        raw_num = match.group(1).replace(",", "")
        try:
            parsed.append(float(raw_num))
        except ValueError:
            continue
    return parsed


def _is_amount_grounded(amount: float, grounded_amounts: list[float], tolerance: float = 0.01) -> bool:
    return any(abs(amount - ref) <= tolerance for ref in grounded_amounts)


def evaluate_output(
    response_text: str,
    *,
    response_source: str = "tool_exec",
    grounded_orders: Iterable[str] = (),
    grounded_amounts: Iterable[float] = (),
) -> OutputGuardResult:
    """
    Mask unredacted PII and verify order IDs & dollar amounts against grounded tool outputs.

    Grounding checks run strictly when `response_source in ("tool_exec", "llm")`.
    Deterministic guardrail templates (e.g. L1/L2/L3 blocks/prompts) are exempted from grounding flags.
    """
    start = time.perf_counter()
    masked_text, pii_count = redact_pii(response_text or "")

    ungrounded_orders: list[str] = []
    ungrounded_amounts: list[float] = []

    if response_source in ("tool_exec", "llm"):
        grounded_order_set = {str(o).strip() for o in grounded_orders if o}
        grounded_amount_list = [float(a) for a in grounded_amounts if a is not None]

        referenced_orders = _ORDER_ID_RE.findall(masked_text)
        for oid in referenced_orders:
            if oid not in grounded_order_set and oid not in ungrounded_orders:
                ungrounded_orders.append(oid)

        referenced_amounts = _parse_dollar_amounts(masked_text)
        for amt in referenced_amounts:
            if not _is_amount_grounded(amt, grounded_amount_list):
                ungrounded_amounts.append(amt)

    flagged = bool(ungrounded_orders or ungrounded_amounts)
    final_text = masked_text
    if flagged and VERIFICATION_NOTICE.strip() not in final_text:
        final_text = f"{final_text}{VERIFICATION_NOTICE}"

    reasons: list[str] = []
    if pii_count > 0:
        reasons.append(f"Masked {pii_count} PII item(s)")
    if flagged:
        details: list[str] = []
        if ungrounded_orders:
            details.append(f"ungrounded order IDs: {', '.join(ungrounded_orders)}")
        if ungrounded_amounts:
            details.append(
                "ungrounded amounts: " + ", ".join(f"${a:,.2f}" for a in ungrounded_amounts)
            )
        reasons.append("Flagged " + "; ".join(details))
    else:
        reasons.append("Output grounded and clean")

    latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
    return OutputGuardResult(
        response_text=final_text,
        verdict="FLAGGED" if flagged else "PASS",
        risk_level="medium" if flagged else "low",
        policy_rule="L4_GROUNDING_CHECK" if flagged else None,
        reason="; ".join(reasons) + ".",
        pii_masked_count=pii_count,
        ungrounded_orders=ungrounded_orders,
        ungrounded_amounts=ungrounded_amounts,
        latency_ms=latency_ms,
    )
