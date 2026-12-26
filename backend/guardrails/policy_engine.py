"""Layer 2: Fail-closed Policy-as-Code YAML evaluator using Python ast (no raw eval)."""

from __future__ import annotations

import ast
import math
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.config import settings


class PolicyEvaluationError(ValueError):
    """Raised when a policy expression cannot be safely or validly evaluated."""


@dataclass
class PolicyDecision:
    action: str  # "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK"
    risk_level: str
    policy_rule: str
    description: str
    latency_ms: float


@lru_cache(maxsize=4)
def load_policies(policies_path: str | None = None) -> dict[str, Any]:
    path = Path(policies_path) if policies_path else Path(settings.POLICIES_PATH)
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict) or "tools" not in data:
        raise PolicyEvaluationError("Invalid policies.yaml structure.")
    return data


def _is_valid_number(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return not (math.isnan(float(value)) or math.isinf(float(value)))
    return False


def _eval_ast_node(node: ast.AST, context: dict[str, Any]) -> Any:
    if isinstance(node, ast.Expression):
        return _eval_ast_node(node.body, context)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float, str, bool)) or node.value is None:
            return node.value
        raise PolicyEvaluationError("Unsupported constant type in policy expression.")

    if isinstance(node, ast.Name):
        if node.id not in context:
            raise PolicyEvaluationError(f"Missing required variable '{node.id}' in tool arguments.")
        val = context[node.id]
        if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
            raise PolicyEvaluationError(f"Invalid float value for '{node.id}'.")
        return val

    if isinstance(node, (ast.List, ast.Tuple)):
        return [_eval_ast_node(elt, context) for elt in node.elts]

    if isinstance(node, ast.UnaryOp):
        operand = _eval_ast_node(node.operand, context)
        if isinstance(node.op, ast.Not):
            return not bool(operand)
        if isinstance(node.op, ast.USub):
            if not _is_valid_number(operand):
                raise PolicyEvaluationError("Unary '-' requires a numeric operand.")
            return -operand
        if isinstance(node.op, ast.UAdd):
            if not _is_valid_number(operand):
                raise PolicyEvaluationError("Unary '+' requires a numeric operand.")
            return +operand
        raise PolicyEvaluationError(f"Unsupported unary operator: {type(node.op).__name__}")

    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            for value in node.values:
                if not bool(_eval_ast_node(value, context)):
                    return False
            return True
        if isinstance(node.op, ast.Or):
            for value in node.values:
                if bool(_eval_ast_node(value, context)):
                    return True
            return False
        raise PolicyEvaluationError(f"Unsupported boolean operator: {type(node.op).__name__}")

    if isinstance(node, ast.Compare):
        left = _eval_ast_node(node.left, context)
        for op, comparator in zip(node.ops, node.comparators):
            right = _eval_ast_node(comparator, context)
            if isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
                if not (_is_valid_number(left) and _is_valid_number(right)):
                    raise PolicyEvaluationError("Ordering comparison requires valid numeric operands (not bool/str/None).")
                if isinstance(op, ast.Lt):
                    ok = left < right
                elif isinstance(op, ast.LtE):
                    ok = left <= right
                elif isinstance(op, ast.Gt):
                    ok = left > right
                else:
                    ok = left >= right
            elif isinstance(op, ast.Eq):
                if isinstance(left, bool) != isinstance(right, bool):
                    ok = False
                else:
                    ok = left == right
            elif isinstance(op, ast.NotEq):
                if isinstance(left, bool) != isinstance(right, bool):
                    ok = True
                else:
                    ok = left != right
            elif isinstance(op, ast.In):
                ok = left in right
            elif isinstance(op, ast.NotIn):
                ok = left not in right
            else:
                raise PolicyEvaluationError(f"Unsupported comparison operator: {type(op).__name__}")

            if not ok:
                return False
            left = right
        return True

    raise PolicyEvaluationError(f"Disallowed AST node in policy expression: {type(node).__name__}")


def safe_eval_condition(condition: str, context: dict[str, Any]) -> bool:
    """Safely evaluate a policy `when` condition using Python's AST."""
    try:
        tree = ast.parse(condition, mode="eval")
    except SyntaxError as exc:
        raise PolicyEvaluationError(f"Invalid policy expression syntax: {exc}") from exc
    return bool(_eval_ast_node(tree, context))


def evaluate_policy(
    tool_name: str | None,
    tool_args: dict[str, Any] | None,
    *,
    policies_path: str | None = None,
) -> PolicyDecision:
    """Evaluate a proposed tool call against policies.yaml (strictly fail-closed)."""
    start = time.perf_counter()

    def _fail_closed(reason: str) -> PolicyDecision:
        latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return PolicyDecision(
            action="BLOCK",
            risk_level="critical",
            policy_rule="DEFAULT_FAIL_CLOSED",
            description=reason,
            latency_ms=latency_ms,
        )

    if not tool_name or not isinstance(tool_name, str):
        return _fail_closed("Missing or invalid tool name; blocked by fail-closed default.")

    try:
        policy_doc = load_policies(policies_path)
    except Exception as exc:
        return _fail_closed(f"Failed to load policies.yaml: {exc}")

    tools_map = policy_doc.get("tools", {})
    tool_spec = tools_map.get(tool_name)
    if not isinstance(tool_spec, dict):
        return _fail_closed(f"Unknown tool '{tool_name}'; blocked by fail-closed default.")

    rules = tool_spec.get("rules", [])
    if not isinstance(rules, list) or not rules:
        return _fail_closed(f"No policy rules defined for '{tool_name}'; blocked by fail-closed default.")

    safe_args = dict(tool_args or {})
    for rule in rules:
        if not isinstance(rule, dict):
            return _fail_closed(f"Malformed rule definition for '{tool_name}'.")
        when_expr = rule.get("when")
        try:
            matched = True if when_expr is None else safe_eval_condition(str(when_expr), safe_args)
        except PolicyEvaluationError as exc:
            return _fail_closed(f"Policy evaluation failed for '{tool_name}': {exc}")

        if matched:
            action = str(rule.get("action", "BLOCK")).upper()
            if action not in {"ALLOW", "REQUIRE_APPROVAL", "BLOCK"}:
                return _fail_closed(f"Invalid policy action '{action}' for rule '{rule.get('id')}'.")
            latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
            return PolicyDecision(
                action=action,
                risk_level=str(rule.get("risk_level", "critical")),
                policy_rule=str(rule.get("id", "UNKNOWN_RULE")),
                description=str(rule.get("description", "")),
                latency_ms=latency_ms,
            )

    return _fail_closed(f"No policy rule matched for '{tool_name}'; blocked by fail-closed default.")
