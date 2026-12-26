"""POST /api/chat route with per-thread locking and pending-interrupt guard."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.agent.graph import has_pending_interrupt
from app.agent.state import build_initial_turn_state
from app.models import ChatRequest, ChatResponse
from guardrails.pipeline import build_chat_response, run_input_guard_and_log

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def post_chat(body: ChatRequest, request: Request) -> ChatResponse:
    thread_id = body.thread_id or f"thr_{uuid.uuid4().hex[:8]}"
    graph = request.app.state.agent_graph
    db_path = request.app.state.db_path
    lock = request.app.state.thread_locks.get(thread_id)

    with lock:
        if has_pending_interrupt(graph, thread_id):
            raise HTTPException(
                status_code=409,
                detail="Thread has a pending approval decision",
            )

        l1, l1_trace = run_input_guard_and_log(
            thread_id=thread_id,
            raw_message=body.message,
            db_path=db_path,
        )
        if not l1.allowed:
            return build_chat_response(
                thread_id=thread_id,
                status="blocked",
                response=l1.reason,
                pending_tool=None,
                guardrail_trace=[l1_trace],
            )

        initial_state = build_initial_turn_state(
            thread_id=thread_id,
            sanitized_message=l1.sanitized_text,
            l1_trace_item=l1_trace,
        )
        config = {"configurable": {"thread_id": thread_id}}
        result: dict[str, Any] = graph.invoke(initial_state, config=config)

        status = str(result.get("status", "completed"))
        pending_tool = result.get("pending_tool")
        if has_pending_interrupt(graph, thread_id):
            status = "awaiting_approval"
            if not pending_tool:
                snapshot = graph.get_state(config)
                pending_tool = (snapshot.values or {}).get("pending_tool")

        return build_chat_response(
            thread_id=thread_id,
            status=status,
            response=str(result.get("response", "")),
            pending_tool=pending_tool,
            guardrail_trace=list(result.get("guardrail_trace", [])),
        )
