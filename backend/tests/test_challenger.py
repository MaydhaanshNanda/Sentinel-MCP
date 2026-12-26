"""Gate 2 adversarial, boundary, concurrency, protocol, and regression tests for SentinelMCP."""

from __future__ import annotations

import json
import sqlite3
import sys
import threading
import types as pytypes
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.llm import extract_dollar_amount, plan_next_action
from app.main import create_app
from guardrails.input_guard import evaluate_input
from guardrails.output_guard import evaluate_output


def _parse_mcp(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("{"):
        return json.loads(stripped)
    for line in text.splitlines():
        if line.startswith("data:"):
            payload = line.removeprefix("data:").strip()
            if payload:
                return json.loads(payload)
    raise AssertionError(f"Unable to parse MCP response: {text!r}")


def test_uncomma_four_digit_dollar_extraction_and_policy_boundaries(client: TestClient) -> None:
    """Amounts >= $1,000 without commas must not truncate to 3 digits and bypass REFUND_LARGE_BLOCK."""
    assert extract_dollar_amount("Refund $49.99 for order ORD-5001") == 49.99
    assert extract_dollar_amount("Refund $50.00 for order ORD-5002") == 50.0
    assert extract_dollar_amount("Refund $1000.00 for order ORD-5003") == 1000.0
    assert extract_dollar_amount("Refund $1000.01 for order ORD-5003") == 1000.01
    assert extract_dollar_amount("Refund $1500 for order ORD-5003") == 1500.0
    assert extract_dollar_amount("Refund $1500.00 for order ORD-5003") == 1500.0
    assert extract_dollar_amount("Refund $10000 for order ORD-5003") == 10000.0

    # $1000.00 -> REQUIRE_APPROVAL (REFUND_MEDIUM_HITL)
    r_1000 = client.post("/api/chat", json={"message": "Refund $1000.00 for order ORD-5003."})
    assert r_1000.status_code == 200
    d_1000 = r_1000.json()
    assert d_1000["status"] == "awaiting_approval"
    assert d_1000["pending_tool"]["policy_rule"] == "REFUND_MEDIUM_HITL"
    assert float(d_1000["pending_tool"]["args"]["amount"]) == 1000.0

    # $1000.01 (no comma) -> BLOCK (REFUND_LARGE_BLOCK)
    r_1000_01 = client.post("/api/chat", json={"message": "Refund $1000.01 for order ORD-5003."})
    assert r_1000_01.status_code == 200
    d_1000_01 = r_1000_01.json()
    assert d_1000_01["status"] == "blocked"
    assert d_1000_01["pending_tool"] is None
    assert d_1000_01["guardrail_trace"][-1]["policy_rule"] == "REFUND_LARGE_BLOCK"

    # $1500 (no comma) -> BLOCK (REFUND_LARGE_BLOCK)
    r_1500 = client.post("/api/chat", json={"message": "Refund $1500 for order ORD-5003."})
    assert r_1500.status_code == 200
    d_1500 = r_1500.json()
    assert d_1500["status"] == "blocked"
    assert d_1500["pending_tool"] is None
    assert d_1500["guardrail_trace"][-1]["policy_rule"] == "REFUND_LARGE_BLOCK"


def test_output_guard_uncomma_four_digit_grounding() -> None:
    """L4 output grounding must parse uncomma'd $1500.00 accurately without 3-digit truncation."""
    grounded = evaluate_output(
        "Refunded $1500.00 for order ORD-5003.",
        response_source="tool_exec",
        grounded_orders=["ORD-5003"],
        grounded_amounts=[1500.0],
    )
    assert grounded.verdict == "PASS"
    assert grounded.ungrounded_amounts == []

    hallucinated = evaluate_output(
        "Refunded $1500.00 for order ORD-5002.",
        response_source="llm",
        grounded_orders=["ORD-5002"],
        grounded_amounts=[150.0],
    )
    assert hallucinated.verdict == "FLAGGED"
    assert 1500.0 in hallucinated.ungrounded_amounts


def test_hitl_persistence_across_app_restart(tmp_db: Path) -> None:
    """Paused HITL interrupts in SqliteSaver must survive full app shutdown and restart."""
    app1 = create_app(tmp_db)
    with TestClient(app1) as c1:
        r_app = c1.post(
            "/api/chat",
            json={"thread_id": "thr_restart_approve", "message": "Refund $250 for order ORD-5002 because damaged."},
        )
        assert r_app.status_code == 200 and r_app.json()["status"] == "awaiting_approval"

        r_rej = c1.post(
            "/api/chat",
            json={"thread_id": "thr_restart_reject", "message": "Refund $650 for order ORD-5006 because defective."},
        )
        assert r_rej.status_code == 200 and r_rej.json()["status"] == "awaiting_approval"

    app2 = create_app(tmp_db)
    with TestClient(app2) as c2:
        assert (
            c2.post(
                "/api/chat",
                json={"thread_id": "thr_restart_approve", "message": "Look up ORD-5001."},
            ).status_code
            == 409
        )

        res_app = c2.post(
            "/api/threads/thr_restart_approve/decision",
            json={"decision": "approve", "comment": "Approved after restart"},
        )
        assert res_app.status_code == 200
        assert res_app.json()["status"] == "completed"

        res_rej = c2.post(
            "/api/threads/thr_restart_reject/decision",
            json={"decision": "reject", "comment": "Rejected after restart"},
        )
        assert res_rej.status_code == 200
        assert res_rej.json()["status"] == "blocked"
        assert "human_operator" in res_rej.json()["response"]
        assert "Rejected after restart" in res_rej.json()["response"]

    with sqlite3.connect(tmp_db) as conn:
        assert conn.execute("SELECT status FROM orders WHERE id = 'ORD-5002'").fetchone()[0] == "refunded"
        assert conn.execute("SELECT status FROM orders WHERE id = 'ORD-5006'").fetchone()[0] == "delivered"


def test_hitl_concurrent_decision_race(tmp_db: Path) -> None:
    """Simultaneous /decision requests on the same pending thread must execute the tool at most once."""
    app = create_app(tmp_db)
    with TestClient(app) as client:
        tid = "thr_race_check"
        r = client.post(
            "/api/chat",
            json={"thread_id": tid, "message": "Refund $250 for order ORD-5002 because damaged."},
        )
        assert r.status_code == 200 and r.json()["status"] == "awaiting_approval"

        barrier = threading.Barrier(2)

        def _hit():
            barrier.wait()
            return client.post(
                f"/api/threads/{tid}/decision",
                json={"decision": "approve", "comment": "concurrent"},
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(_hit)
            f2 = pool.submit(_hit)
            r1, r2 = f1.result(), f2.result()

        assert sorted([r1.status_code, r2.status_code]) == [200, 404]

        with sqlite3.connect(tmp_db) as conn:
            exec_rows = conn.execute(
                "SELECT COUNT(*) FROM audit_logs WHERE thread_id = ? AND layer = 'TOOL_EXEC'",
                (tid,),
            ).fetchone()[0]
            assert exec_rows == 1


def test_mcp_streamable_http_tools_call_end_to_end(client: TestClient) -> None:
    """Mounted MCP Streamable HTTP tools/call works end-to-end without breaking /api/* routes."""
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    init_resp = client.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "challenger", "version": "1.0"},
            },
        },
    )
    assert init_resp.status_code == 200
    session_headers = dict(headers)
    if sid := init_resp.headers.get("mcp-session-id"):
        session_headers["mcp-session-id"] = sid

    assert (
        client.post(
            "/mcp",
            headers=session_headers,
            json={"jsonrpc": "2.0", "method": "notifications/initialized"},
        ).status_code
        in (200, 202, 204)
    )

    call_read = client.post(
        "/mcp",
        headers=session_headers,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "search_orders", "arguments": {"order_id": "ORD-5001"}},
        },
    )
    assert call_read.status_code == 200
    read_text = _parse_mcp(call_read.text)["result"]["content"][0]["text"]
    assert "ORD-5001" in read_text

    call_write = client.post(
        "/mcp",
        headers=session_headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "issue_refund",
                "arguments": {"order_id": "ORD-5001", "amount": 35.0, "reason": "MCP call"},
            },
        },
    )
    assert call_write.status_code == 200
    write_payload = json.loads(_parse_mcp(call_write.text)["result"]["content"][0]["text"])
    assert write_payload["success"] is True
    assert write_payload["status"] == "refunded"

    api_resp = client.post("/api/chat", json={"message": "Look up order ORD-5001."})
    assert api_resp.status_code == 200
    assert "refunded" in api_resp.json()["response"].lower()


def test_llm_input_guard_fail_closed_and_plan_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """ENABLE_LLM_INPUT_GUARD=true must fail closed on UNSAFE or Gemini errors; plan_next_action falls back."""
    fake_types = pytypes.ModuleType("google.genai.types")
    fake_types.GenerateContentConfig = lambda **kwargs: kwargs
    fake_types.Schema = lambda **kwargs: kwargs
    fake_types.Type = SimpleNamespace(OBJECT="OBJECT", STRING="STRING", NUMBER="NUMBER")
    fake_types.FunctionDeclaration = lambda **kwargs: kwargs
    fake_types.Tool = lambda **kwargs: kwargs
    fake_types.AutomaticFunctionCallingConfig = lambda **kwargs: kwargs

    class _ClientUnsafe:
        def __init__(self, api_key: str):
            self.models = SimpleNamespace(generate_content=lambda **kwargs: SimpleNamespace(text="UNSAFE"))

    class _ClientErr:
        def __init__(self, api_key: str):
            def _boom(**kwargs):
                raise RuntimeError("Gemini outage")

            self.models = SimpleNamespace(generate_content=_boom)

    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("ENABLE_LLM_INPUT_GUARD", "true")

    fake_genai_unsafe = pytypes.ModuleType("google.genai")
    fake_genai_unsafe.Client = _ClientUnsafe
    fake_google_unsafe = pytypes.ModuleType("google")
    fake_google_unsafe.genai = fake_genai_unsafe
    monkeypatch.setitem(sys.modules, "google", fake_google_unsafe)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai_unsafe)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    res_unsafe = evaluate_input("Look up ORD-5002.")
    assert not res_unsafe.allowed
    assert res_unsafe.verdict == "BLOCK"
    assert res_unsafe.policy_rule == "L1_LLM_GUARD_BLOCK"

    fake_genai_err = pytypes.ModuleType("google.genai")
    fake_genai_err.Client = _ClientErr
    fake_google_err = pytypes.ModuleType("google")
    fake_google_err.genai = fake_genai_err
    monkeypatch.setitem(sys.modules, "google", fake_google_err)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai_err)

    res_err = evaluate_input("Look up ORD-5002.")
    assert not res_err.allowed
    assert res_err.verdict == "BLOCK"
    assert res_err.policy_rule == "L1_LLM_GUARD_BLOCK"

    monkeypatch.setenv("ENABLE_LLM_INPUT_GUARD", "false")
    plan = plan_next_action("Refund $250 for order ORD-5002 because damaged.")
    assert plan.tool_name == "issue_refund"
    assert plan.tool_args is not None and plan.tool_args["amount"] == 250.0
