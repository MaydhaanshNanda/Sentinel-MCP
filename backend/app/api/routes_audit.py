"""GET /api/audit-logs and GET /api/health routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from app.config import resolve_gemini_model
from app.db import check_db_health
from app.models import AuditLogsResponse, HealthResponse
from guardrails.audit_logger import query_audit_logs

router = APIRouter(prefix="/api", tags=["audit"])


@router.get("/audit-logs", response_model=AuditLogsResponse)
def get_audit_logs(
    request: Request,
    thread_id: str | None = None,
    verdict: str | None = None,
    layer: str | None = None,
    tool_name: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> AuditLogsResponse:
    return query_audit_logs(
        thread_id=thread_id,
        verdict=verdict,
        layer=layer,
        tool_name=tool_name,
        limit=limit,
        db_path=request.app.state.db_path,
    )


@router.get("/health", response_model=HealthResponse)
def get_health(request: Request) -> HealthResponse:
    db_ok = check_db_health(request.app.state.db_path)
    if not db_ok:
        raise HTTPException(status_code=503, detail="Database connectivity check failed")
    return HealthResponse(
        status="ok",
        db="connected",
        mcp="mounted",
        model=resolve_gemini_model(),
    )
