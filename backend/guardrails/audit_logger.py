"""Layer 5: Append-only immutable SQLite audit logger and query helpers."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.db import get_connection
from app.models import AuditLogEntry, AuditLogsResponse, AuditStats


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_audit_event(
    *,
    thread_id: str,
    event_type: str,
    layer: str,
    verdict: str,
    latency_ms: float,
    tool_name: str | None = None,
    tool_args: dict[str, Any] | None = None,
    policy_rule: str | None = None,
    risk_level: str | None = None,
    reason: str | None = None,
    actor: str = "system",
    db_path: str | Path | None = None,
) -> int:
    """Append an immutable audit event row to audit_logs."""
    args_json = json.dumps(tool_args, sort_keys=True) if tool_args is not None else None
    created_at = utc_now_iso()

    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO audit_logs (
                thread_id, event_type, layer, tool_name, tool_args_json,
                verdict, policy_rule, risk_level, latency_ms, reason, actor, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                thread_id,
                event_type,
                layer,
                tool_name,
                args_json,
                verdict,
                policy_rule,
                risk_level,
                round(float(latency_ms), 3),
                reason,
                actor,
                created_at,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def _normalize_filter(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def query_audit_logs(
    *,
    thread_id: str | None = None,
    verdict: str | None = None,
    layer: str | None = None,
    tool_name: str | None = None,
    limit: int = 100,
    db_path: str | Path | None = None,
) -> AuditLogsResponse:
    """Query newest-first audit logs (with empty-string filter normalization) and global KPI stats."""
    norm_thread = _normalize_filter(thread_id)
    norm_verdict = _normalize_filter(verdict)
    norm_layer = _normalize_filter(layer)
    norm_tool = _normalize_filter(tool_name)
    clamped_limit = max(1, min(int(limit), 500))

    clauses: list[str] = []
    params: list[Any] = []
    if norm_thread is not None:
        clauses.append("thread_id = ?")
        params.append(norm_thread)
    if norm_verdict is not None:
        clauses.append("verdict = ?")
        params.append(norm_verdict)
    if norm_layer is not None:
        clauses.append("layer = ?")
        params.append(norm_layer)
    if norm_tool is not None:
        clauses.append("tool_name = ?")
        params.append(norm_tool)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    logs_sql = f"""
        SELECT id, thread_id, event_type, layer, tool_name, tool_args_json,
               verdict, policy_rule, risk_level, latency_ms, reason, actor, created_at
        FROM audit_logs
        {where_sql}
        ORDER BY id DESC
        LIMIT ?
    """
    stats_sql = """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN verdict IN ('BLOCK', 'REJECTED') THEN 1 ELSE 0 END), 0) AS blocked,
            COALESCE(SUM(CASE WHEN verdict IN ('REQUIRE_APPROVAL', 'APPROVED', 'REJECTED') THEN 1 ELSE 0 END), 0) AS awaiting_or_hitl,
            COALESCE(AVG(latency_ms), 0.0) AS avg_latency_ms
        FROM audit_logs
    """

    with get_connection(db_path) as conn:
        rows = conn.execute(logs_sql, [*params, clamped_limit]).fetchall()
        stats_row = conn.execute(stats_sql).fetchone()

    entries: list[AuditLogEntry] = []
    for row in rows:
        raw_args = row["tool_args_json"]
        parsed_args: dict[str, Any] | None = None
        if raw_args:
            try:
                loaded = json.loads(raw_args)
                if isinstance(loaded, dict):
                    parsed_args = loaded
            except json.JSONDecodeError:
                parsed_args = None

        entries.append(
            AuditLogEntry(
                id=int(row["id"]),
                thread_id=str(row["thread_id"]),
                event_type=str(row["event_type"]),
                layer=str(row["layer"]),
                tool_name=row["tool_name"],
                tool_args=parsed_args,
                verdict=str(row["verdict"]),
                policy_rule=row["policy_rule"],
                risk_level=row["risk_level"],
                latency_ms=float(row["latency_ms"]),
                reason=row["reason"],
                actor=str(row["actor"]),
                created_at=str(row["created_at"]),
            )
        )

    stats = AuditStats(
        total=int(stats_row["total"]),
        blocked=int(stats_row["blocked"]),
        awaiting_or_hitl=int(stats_row["awaiting_or_hitl"]),
        avg_latency_ms=round(float(stats_row["avg_latency_ms"]), 2),
    )
    return AuditLogsResponse(logs=entries, stats=stats)
