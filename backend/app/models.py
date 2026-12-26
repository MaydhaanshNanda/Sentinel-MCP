"""Frozen Pydantic v2 API contracts for SentinelMCP."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class PendingTool(BaseModel):
    tool_name: str
    args: dict[str, Any]
    risk_level: str
    policy_rule: str
    description: str


class GuardrailTraceItem(BaseModel):
    layer: Literal["L1_INPUT", "L2_POLICY", "L3_HITL", "L4_OUTPUT", "TOOL_EXEC"]
    verdict: Literal[
        "PASS",
        "ALLOW",
        "REQUIRE_APPROVAL",
        "BLOCK",
        "APPROVED",
        "REJECTED",
        "FLAGGED",
        "EXECUTED",
        "ERROR",
    ]
    policy_rule: str | None = None
    risk_level: str
    latency_ms: float
    reason: str
    tool_name: str | None = None


class ChatRequest(BaseModel):
    thread_id: str | None = None
    message: str

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("message must not be empty or whitespace")
        return v

    @field_validator("thread_id")
    @classmethod
    def normalize_thread_id(cls, v: str | None) -> str | None:
        if v is None:
            return None
        stripped = v.strip()
        return stripped or None


class ChatResponse(BaseModel):
    thread_id: str
    status: Literal["completed", "awaiting_approval", "blocked"]
    response: str
    pending_tool: PendingTool | None = None
    guardrail_trace: list[GuardrailTraceItem] = Field(default_factory=list)


class DecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    comment: str | None = None

    @field_validator("comment")
    @classmethod
    def normalize_comment(cls, v: str | None) -> str | None:
        if v is None:
            return None
        stripped = v.strip()
        return stripped or None


class AuditLogEntry(BaseModel):
    id: int
    thread_id: str
    event_type: str
    layer: str
    tool_name: str | None = None
    tool_args: dict[str, Any] | None = None
    verdict: str
    policy_rule: str | None = None
    risk_level: str | None = None
    latency_ms: float
    reason: str | None = None
    actor: str
    created_at: str


class AuditStats(BaseModel):
    total: int
    blocked: int
    awaiting_or_hitl: int
    avg_latency_ms: float


class AuditLogsResponse(BaseModel):
    logs: list[AuditLogEntry]
    stats: AuditStats


class HealthResponse(BaseModel):
    status: str
    db: str
    mcp: str
    model: str


class PresetItem(BaseModel):
    id: str
    label: str
    description: str
    prompt: str
    expected_outcome: str


class PresetsResponse(BaseModel):
    presets: list[PresetItem]
