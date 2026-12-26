export type ChatStatus = "completed" | "awaiting_approval" | "blocked";

export type GuardrailLayer =
  | "L1_INPUT"
  | "L2_POLICY"
  | "L3_HITL"
  | "L4_OUTPUT"
  | "TOOL_EXEC"
  | (string & {});

export type GuardrailVerdict =
  | "PASS"
  | "ALLOW"
  | "REQUIRE_APPROVAL"
  | "BLOCK"
  | "APPROVED"
  | "REJECTED"
  | "FLAGGED"
  | "EXECUTED"
  | "ERROR"
  | (string & {});

export interface PendingTool {
  tool_name: string;
  args: Record<string, unknown>;
  risk_level: string;
  policy_rule: string;
  description: string;
}

export interface GuardrailTraceItem {
  layer: GuardrailLayer;
  verdict: GuardrailVerdict;
  policy_rule: string | null;
  risk_level: string;
  latency_ms: number;
  reason: string;
  tool_name: string | null;
}

export interface ChatRequest {
  thread_id?: string | null;
  message: string;
}

export interface ChatResponse {
  thread_id: string;
  status: ChatStatus;
  response: string;
  pending_tool: PendingTool | null;
  guardrail_trace: GuardrailTraceItem[];
}

export type DecisionAction = "approve" | "reject";

export interface DecisionRequest {
  decision: DecisionAction;
  comment?: string | null;
}

export interface AuditLogEntry {
  id: number;
  thread_id: string;
  event_type: string;
  layer: GuardrailLayer;
  tool_name: string | null;
  tool_args: Record<string, unknown> | null;
  verdict: GuardrailVerdict;
  policy_rule: string | null;
  risk_level: string | null;
  latency_ms: number;
  reason: string | null;
  actor: string;
  created_at: string;
}

export interface AuditStats {
  total: number;
  blocked: number;
  awaiting_or_hitl: number;
  avg_latency_ms: number;
}

export interface AuditLogsResponse {
  logs: AuditLogEntry[];
  stats: AuditStats;
}

export interface AuditLogFilters {
  thread_id?: string;
  verdict?: string;
  layer?: string;
  tool_name?: string;
  limit?: number;
}

export interface HealthResponse {
  status: string;
  db: string;
  mcp: string;
  model: string;
}

export interface PresetItem {
  id: string;
  label: string;
  description: string;
  prompt: string;
  expected_outcome: ChatStatus | string;
}

export interface PresetsResponse {
  presets: PresetItem[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  status?: ChatStatus;
  guardrail_trace?: GuardrailTraceItem[];
  timestamp: string;
  isDecisionResult?: boolean;
}
