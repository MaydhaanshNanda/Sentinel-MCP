"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError,
  fetchAuditLogs,
  fetchHealth,
  fetchPresets,
  sendChatMessage,
  submitHitlDecision,
} from "@/lib/api";
import type {
  AuditLogEntry,
  AuditLogFilters,
  AuditStats,
  ChatMessage,
  DecisionAction,
  HealthResponse,
  PendingTool,
  PresetItem,
} from "@/lib/types";

const DEFAULT_STATS: AuditStats = {
  total: 0,
  blocked: 0,
  awaiting_or_hitl: 0,
  avg_latency_ms: 0,
};

function makeMessageId(prefix: string): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${prefix}_${crypto.randomUUID().slice(0, 8)}`;
  }
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
}

export interface AuditFilterState {
  verdict: string;
  layer: string;
  tool_name: string;
  search: string;
}

export function useSentinelChat() {
  const [threadId, setThreadId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pendingTool, setPendingTool] = useState<PendingTool | null>(null);

  const [isSending, setIsSending] = useState(false);
  const [isDeciding, setIsDeciding] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [presets, setPresets] = useState<PresetItem[]>([]);

  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [auditStats, setAuditStats] = useState<AuditStats>(DEFAULT_STATS);
  const [isRefreshingAudit, setIsRefreshingAudit] = useState(false);
  const [auditError, setAuditError] = useState<string | null>(null);

  const [auditFilters, setAuditFilters] = useState<AuditFilterState>({
    verdict: "",
    layer: "",
    tool_name: "",
    search: "",
  });

  const filtersRef = useRef(auditFilters);
  filtersRef.current = auditFilters;
  const auditAbortControllerRef = useRef<AbortController | null>(null);
  const auditRequestSeqRef = useRef(0);

  const refreshHealth = useCallback(async () => {
    try {
      const data = await fetchHealth();
      setHealth(data);
      setHealthError(null);
    } catch (err) {
      setHealth(null);
      setHealthError(
        err instanceof Error ? err.message : "Backend unreachable"
      );
    }
  }, []);

  const refreshAuditLogs = useCallback(
    async (overrideFilters?: Partial<AuditFilterState>) => {
      auditAbortControllerRef.current?.abort();
      const controller = new AbortController();
      auditAbortControllerRef.current = controller;
      const requestSeq = ++auditRequestSeqRef.current;

      const active = { ...filtersRef.current, ...(overrideFilters ?? {}) };
      const apiFilters: AuditLogFilters = {
        verdict: active.verdict || undefined,
        layer: active.layer || undefined,
        tool_name: active.tool_name || undefined,
        limit: 100,
      };
      setIsRefreshingAudit(true);
      try {
        const data = await fetchAuditLogs(apiFilters, {
          signal: controller.signal,
        });
        if (
          controller.signal.aborted ||
          requestSeq !== auditRequestSeqRef.current
        ) {
          return;
        }
        setAuditLogs(data.logs);
        setAuditStats(data.stats);
        setAuditError(null);
      } catch (err) {
        const isAbort =
          (err instanceof DOMException && err.name === "AbortError") ||
          (err instanceof Error && err.name === "AbortError") ||
          controller.signal.aborted;
        if (isAbort || requestSeq !== auditRequestSeqRef.current) {
          return;
        }
        setAuditError(
          err instanceof Error ? err.message : "Failed to load audit logs"
        );
      } finally {
        if (requestSeq === auditRequestSeqRef.current) {
          setIsRefreshingAudit(false);
        }
      }
    },
    []
  );

  useEffect(() => {
    void refreshHealth();
    void fetchPresets()
      .then((res) => setPresets(res.presets))
      .catch(() => {
        // Keep empty presets list if backend is offline
      });
    void refreshAuditLogs();

    return () => {
      auditAbortControllerRef.current?.abort();
    };
  }, [refreshHealth, refreshAuditLogs]);

  const updateAuditFilter = useCallback(
    (key: keyof AuditFilterState, value: string) => {
      const next: AuditFilterState = { ...filtersRef.current, [key]: value };
      filtersRef.current = next;
      setAuditFilters(next);
      if (key !== "search") {
        void refreshAuditLogs(next);
      }
    },
    [refreshAuditLogs]
  );

  const resetAuditFilters = useCallback(() => {
    const cleared: AuditFilterState = {
      verdict: "",
      layer: "",
      tool_name: "",
      search: "",
    };
    filtersRef.current = cleared;
    setAuditFilters(cleared);
    void refreshAuditLogs(cleared);
  }, [refreshAuditLogs]);

  const filteredAuditLogs = useMemo(() => {
    const q = auditFilters.search.trim().toLowerCase();
    if (!q) return auditLogs;
    return auditLogs.filter((entry) => {
      const haystacks = [
        entry.thread_id,
        entry.layer,
        entry.verdict,
        entry.event_type,
        entry.tool_name ?? "",
        entry.policy_rule ?? "",
        entry.risk_level ?? "",
        entry.reason ?? "",
        entry.actor,
        entry.tool_args ? JSON.stringify(entry.tool_args) : "",
      ];
      return haystacks.some((h) => h.toLowerCase().includes(q));
    });
  }, [auditLogs, auditFilters.search]);

  const dispatchChat = useCallback(
    async (
      rawMessage: string,
      options?: { forceNewThread?: boolean }
    ): Promise<void> => {
      const trimmed = rawMessage.trim();
      if (!trimmed || isSending || isDeciding) return;

      const forceNew = options?.forceNewThread ?? false;

      if (!forceNew && pendingTool !== null) {
        setChatError(
          "Resolve the pending Human-in-the-Loop approval card (Approve or Reject) or start a New Thread before sending another message."
        );
        return;
      }

      const activeThreadId = forceNew ? null : threadId;
      if (forceNew) {
        setThreadId(null);
        setPendingTool(null);
        setMessages([]);
      }

      setChatError(null);
      setIsSending(true);

      const userMsg: ChatMessage = {
        id: makeMessageId("usr"),
        role: "user",
        content: trimmed,
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);

      try {
        const res = await sendChatMessage({
          thread_id: activeThreadId,
          message: trimmed,
        });

        setThreadId(res.thread_id);
        setPendingTool(
          res.status === "awaiting_approval" ? res.pending_tool : null
        );

        const assistantMsg: ChatMessage = {
          id: makeMessageId("ast"),
          role: "assistant",
          content: res.response,
          status: res.status,
          guardrail_trace: res.guardrail_trace,
          timestamp: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, assistantMsg]);
      } catch (err) {
        const detail =
          err instanceof ApiError
            ? err.detail
            : err instanceof Error
              ? err.message
              : "Failed to contact SentinelMCP backend.";
        setChatError(detail);
      } finally {
        setIsSending(false);
        void refreshAuditLogs();
      }
    },
    [isSending, isDeciding, pendingTool, threadId, refreshAuditLogs]
  );

  const sendMessage = useCallback(
    async (text: string) => {
      await dispatchChat(text, { forceNewThread: false });
    },
    [dispatchChat]
  );

  const runPreset = useCallback(
    async (preset: PresetItem) => {
      // If a thread is paused on HITL, start a fresh thread cleanly so one-click presets never collide with 409 Conflict.
      await dispatchChat(preset.prompt, {
        forceNewThread: pendingTool !== null,
      });
    },
    [dispatchChat, pendingTool]
  );

  const decidePendingTool = useCallback(
    async (decision: DecisionAction, comment?: string) => {
      if (!threadId || pendingTool === null || isDeciding || isSending) return;
      setChatError(null);
      setIsDeciding(true);

      try {
        const res = await submitHitlDecision(threadId, {
          decision,
          comment: comment?.trim() ? comment.trim() : null,
        });

        setPendingTool(
          res.status === "awaiting_approval" ? res.pending_tool : null
        );

        const decisionMsg: ChatMessage = {
          id: makeMessageId("dec"),
          role: "assistant",
          content: res.response,
          status: res.status,
          guardrail_trace: res.guardrail_trace,
          timestamp: new Date().toISOString(),
          isDecisionResult: true,
        };
        setMessages((prev) => [...prev, decisionMsg]);
      } catch (err) {
        const detail =
          err instanceof ApiError
            ? err.detail
            : err instanceof Error
              ? err.message
              : "Failed to submit operator decision.";
        setChatError(detail);
      } finally {
        setIsDeciding(false);
        void refreshAuditLogs();
      }
    },
    [threadId, pendingTool, isDeciding, isSending, refreshAuditLogs]
  );

  const resetThread = useCallback(() => {
    setThreadId(null);
    setMessages([]);
    setPendingTool(null);
    setChatError(null);
  }, []);

  return {
    threadId,
    messages,
    pendingTool,
    isSending,
    isDeciding,
    chatError,
    health,
    healthError,
    presets,
    auditLogs: filteredAuditLogs,
    totalLoadedAuditLogs: auditLogs.length,
    auditStats,
    isRefreshingAudit,
    auditError,
    auditFilters,
    sendMessage,
    runPreset,
    decidePendingTool,
    resetThread,
    refreshHealth,
    refreshAuditLogs,
    updateAuditFilter,
    resetAuditFilters,
  };
}
