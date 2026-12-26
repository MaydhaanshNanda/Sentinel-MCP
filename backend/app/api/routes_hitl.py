"""POST /api/threads/{thread_id}/decision route for HITL approve/reject."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from langgraph.types import Command

from app.agent.graph import has_pending_interrupt
from app.models import ChatResponse, DecisionRequest
from guardrails.pipeline import build_chat_response

router = APIRouter(prefix="/api", tags=["hitl"])


@router.post("/threads/{thread_id}/decision", response_model=ChatResponse)
def post_decision(thread_id: str, body: DecisionRequest, request: Request) -> ChatResponse:
    graph = request.app.state.agent_graph
    lock = request.app.state.thread_locks.get(thread_id)

    with lock:
        if not has_pending_interrupt(graph, thread_id):
            raise HTTPException(
                status_code=404,
                detail="No pending approval for thread_id",
            )

        config = {"configurable": {"thread_id": thread_id}}
        result: dict[str, Any] = graph.invoke(
            Command(resume={"decision": body.decision, "comment": body.comment}),
            config=config,
        )

        return build_chat_response(
            thread_id=thread_id,
            status=str(result.get("status", "completed")),
            response=str(result.get("response", "")),
            pending_tool=None,
            guardrail_trace=list(result.get("guardrail_trace", [])),
        )
