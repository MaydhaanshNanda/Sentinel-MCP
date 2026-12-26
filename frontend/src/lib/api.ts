import type {
  AuditLogFilters,
  AuditLogsResponse,
  ChatRequest,
  ChatResponse,
  DecisionRequest,
  HealthResponse,
  PresetsResponse,
} from "./types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson<T>(
  path: string,
  init?: RequestInit
): Promise<T> {
  const url = `${API_BASE_URL.replace(/\/+$/, "")}${path}`;
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string; message?: string };
      if (typeof data?.detail === "string" && data.detail.trim()) {
        detail = data.detail;
      } else if (typeof data?.message === "string" && data.message.trim()) {
        detail = data.message;
      }
    } catch {
      // Fallback to status text if JSON parsing fails
      if (response.statusText) {
        detail = `${response.status} ${response.statusText}`;
      }
    }
    throw new ApiError(response.status, detail);
  }

  return (await response.json()) as T;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/health", { method: "GET" });
}

export async function fetchPresets(): Promise<PresetsResponse> {
  return requestJson<PresetsResponse>("/api/presets", { method: "GET" });
}

export async function sendChatMessage(
  payload: ChatRequest
): Promise<ChatResponse> {
  return requestJson<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function submitHitlDecision(
  threadId: string,
  payload: DecisionRequest
): Promise<ChatResponse> {
  return requestJson<ChatResponse>(
    `/api/threads/${encodeURIComponent(threadId)}/decision`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function fetchAuditLogs(
  filters: AuditLogFilters = {},
  options?: { signal?: AbortSignal }
): Promise<AuditLogsResponse> {
  const params = new URLSearchParams();
  if (filters.thread_id?.trim()) {
    params.set("thread_id", filters.thread_id.trim());
  }
  if (filters.verdict?.trim()) {
    params.set("verdict", filters.verdict.trim());
  }
  if (filters.layer?.trim()) {
    params.set("layer", filters.layer.trim());
  }
  if (filters.tool_name?.trim()) {
    params.set("tool_name", filters.tool_name.trim());
  }
  if (typeof filters.limit === "number" && filters.limit > 0) {
    params.set("limit", String(filters.limit));
  }

  const query = params.toString();
  return requestJson<AuditLogsResponse>(
    `/api/audit-logs${query ? `?${query}` : ""}`,
    { method: "GET", signal: options?.signal }
  );
}
