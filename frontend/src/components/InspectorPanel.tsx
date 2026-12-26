"use client";

import { useId } from "react";
import {
  AlertCircle,
  Clock,
  Database,
  Gauge,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import type { AuditFilterState } from "@/hooks/useSentinelChat";
import type { AuditLogEntry, AuditStats } from "@/lib/types";
import { AuditTable } from "./AuditTable";

interface InspectorPanelProps {
  logs: AuditLogEntry[];
  stats: AuditStats;
  filters: AuditFilterState;
  isRefreshing: boolean;
  auditError: string | null;
  onRefresh: () => Promise<void>;
  onFilterChange: (key: keyof AuditFilterState, value: string) => void;
  onResetFilters: () => void;
}

export function InspectorPanel({
  logs,
  stats,
  filters,
  isRefreshing,
  auditError,
  onRefresh,
  onFilterChange,
  onResetFilters,
}: InspectorPanelProps) {
  const headingId = useId();

  return (
    <section
      aria-labelledby={headingId}
      className="flex min-h-[560px] flex-col rounded-lg border border-[#27272A] bg-[#111113] lg:h-[calc(100dvh-164px)]"
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#27272A] px-4 py-3">
        <div>
          <h2
            id={headingId}
            className="text-sm font-semibold tracking-tight text-[#F4F4F5]"
          >
            Guardrail &amp; Audit Inspector
          </h2>
          <p className="text-[11px] text-[#A1A1AA]">
            Append-only L5 telemetry from <code className="font-mono">sentinel.db</code>
          </p>
        </div>

        <button
          type="button"
          onClick={() => void onRefresh()}
          disabled={isRefreshing}
          className="inline-flex min-h-[32px] items-center gap-1.5 rounded-md border border-[#27272A] bg-[#18181B] px-2.5 py-1 text-xs font-medium text-[#F4F4F5] transition-colors hover:border-[#F4F4F5] hover:bg-[#27272A] disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          Refresh
        </button>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-2.5 border-b border-[#27272A] bg-[#18181B]/60 p-3.5 sm:grid-cols-4">
        <div className="rounded-md border border-[#27272A] bg-[#111113] px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#A1A1AA]">
            <span>Total Events</span>
            <Database className="h-3.5 w-3.5 text-[#71717A]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#F4F4F5]">
            {stats.total}
          </div>
        </div>

        <div className="rounded-md border border-[#991B1B] bg-[#450A0A]/40 px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#FCA5A5]">
            <span>Blocked</span>
            <ShieldAlert className="h-3.5 w-3.5 text-[#F87171]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#FCA5A5]">
            {stats.blocked}
          </div>
        </div>

        <div className="rounded-md border border-[#92400E] bg-[#451A03]/40 px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#FCD34D]">
            <span>HITL Gates</span>
            <Clock className="h-3.5 w-3.5 text-[#FBBF24]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#FCD34D]">
            {stats.awaiting_or_hitl}
          </div>
        </div>

        <div className="rounded-md border border-[#27272A] bg-[#111113] px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#A1A1AA]">
            <span>Avg Latency</span>
            <Gauge className="h-3.5 w-3.5 text-[#71717A]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#F4F4F5]">
            {stats.avg_latency_ms.toFixed(2)}
            <span className="ml-0.5 text-xs font-normal text-[#A1A1AA]">ms</span>
          </div>
        </div>
      </div>

      {/* Error Notice */}
      {auditError && (
        <div
          role="alert"
          className="mx-3.5 mt-3 flex items-start gap-2 rounded-md border border-[#991B1B] bg-[#450A0A]/50 px-3 py-2 text-xs text-[#FCA5A5]"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{auditError}</span>
        </div>
      )}

      {/* Filterable Audit Log Table */}
      <div className="flex min-h-0 flex-1 flex-col p-3.5">
        <AuditTable
          logs={logs}
          filters={filters}
          onFilterChange={onFilterChange}
          onResetFilters={onResetFilters}
        />
      </div>
    </section>
  );
}
