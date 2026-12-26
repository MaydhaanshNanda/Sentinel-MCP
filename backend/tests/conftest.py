"""Shared pytest fixtures and black-box evaluation helpers for SentinelMCP."""

from __future__ import annotations

import importlib
import inspect
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def tmp_db(tmp_path: Path) -> Path:
    """Provide an isolated temporary SQLite database path per test."""
    return tmp_path / "test_sentinel.db"


@pytest.fixture(autouse=True)
def offline_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Force deterministic offline execution without external LLM calls."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("ENABLE_LLM_INPUT_GUARD", "false")


@pytest.fixture
def client(tmp_db: Path, offline_env: None) -> Iterator[TestClient]:
    """Create a FastAPI TestClient wired to an isolated SQLite DB with lifespan active."""
    from app.main import create_app

    app = create_app(tmp_db)
    with TestClient(app) as test_client:
        yield test_client


def _extract_attr_or_key(obj: Any, *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(obj, dict) and name in obj:
            return obj[name]
        if hasattr(obj, name):
            return getattr(obj, name)
    return default


def eval_policy_blackbox(tool_name: str, tool_args: dict[str, Any]) -> dict[str, Any]:
    """Invoke Layer 2 policy evaluation against policies.yaml via public module interface."""
    mod = importlib.import_module("guardrails.policy_engine")

    evaluator = None
    for class_name in ("PolicyEngine",):
        cls = getattr(mod, class_name, None)
        if cls is not None:
            instance = cls()
            evaluator = getattr(instance, "evaluate", None)
            if callable(evaluator):
                break

    if evaluator is None:
        for fn_name in ("evaluate_policy", "evaluate", "check_policy"):
            fn = getattr(mod, fn_name, None)
            if callable(fn):
                evaluator = fn
                break

    if evaluator is None:
        raise AssertionError("No policy evaluator entrypoint found in guardrails.policy_engine")

    result = evaluator(tool_name, tool_args)
    return {
        "action": _extract_attr_or_key(result, "action", "verdict"),
        "policy_rule": _extract_attr_or_key(result, "policy_rule", "rule_id"),
        "risk_level": _extract_attr_or_key(result, "risk_level"),
        "reason": _extract_attr_or_key(result, "reason", "description", default=""),
    }


def eval_output_guard_blackbox(
    text: str,
    grounded_orders: list[str] | None = None,
    grounded_amounts: list[float] | None = None,
    response_source: str = "llm",
) -> dict[str, Any]:
    """Invoke Layer 4 output guardrail via public module interface."""
    mod = importlib.import_module("guardrails.output_guard")

    fn = None
    for class_name in ("OutputGuard",):
        cls = getattr(mod, class_name, None)
        if cls is not None:
            instance = cls()
            for method_name in ("check", "evaluate", "guard", "run"):
                candidate = getattr(instance, method_name, None)
                if callable(candidate):
                    fn = candidate
                    break
        if fn is not None:
            break

    if fn is None:
        for fn_name in ("guard_output", "check_output", "evaluate_output", "run_output_guard"):
            candidate = getattr(mod, fn_name, None)
            if callable(candidate):
                fn = candidate
                break

    if fn is None:
        raise AssertionError("No output guard entrypoint found in guardrails.output_guard")

    sig = inspect.signature(fn)
    kwargs: dict[str, Any] = {}
    params = sig.parameters
    if "grounded_orders" in params:
        kwargs["grounded_orders"] = grounded_orders or []
    if "grounded_amounts" in params:
        kwargs["grounded_amounts"] = grounded_amounts or []
    if "response_source" in params:
        kwargs["response_source"] = response_source

    first_param = next(iter(params))
    if first_param in ("text", "response", "output_text"):
        kwargs[first_param] = text
        result = fn(**kwargs)
    else:
        result = fn(text, **kwargs)

    # Support either tuple (sanitized_text, trace_item) or object/dict
    if isinstance(result, tuple) and len(result) >= 2:
        sanitized, trace = result[0], result[1]
        return {
            "text": sanitized,
            "verdict": _extract_attr_or_key(trace, "verdict", "action"),
            "risk_level": _extract_attr_or_key(trace, "risk_level"),
            "reason": _extract_attr_or_key(trace, "reason", default=""),
        }

    return {
        "text": _extract_attr_or_key(result, "text", "sanitized_text", "output_text", "response", default=text),
        "verdict": _extract_attr_or_key(result, "verdict", "action"),
        "risk_level": _extract_attr_or_key(result, "risk_level"),
        "reason": _extract_attr_or_key(result, "reason", default=""),
    }
