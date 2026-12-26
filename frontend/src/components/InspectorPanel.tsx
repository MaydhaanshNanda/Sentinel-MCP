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
      className="flex min-h-[560px] flex-col rounded-lg border border-[#E4E4E7] bg-white lg:h-[calc(100dvh-164px)]"
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E4E4E7] px-4 py-3">
        <div>
          <h2
            id={headingId}
            className="text-sm font-semibold tracking-tight text-[#111827]"
          >
            Guardrail &amp; Audit Inspector
          </h2>
          <p className="text-[11px] text-[#4B5563]">
            Append-only L5 telemetry from <code className="font-mono">sentinel.db</code>
          </p>
        </div>

        <button
          type="button"
          onClick={() => void onRefresh()}
          disabled={isRefreshing}
          className="inline-flex min-h-[32px] items-center gap-1.5 rounded-md border border-[#E4E4E7] bg-white px-2.5 py-1 text-xs font-medium text-[#111827] transition-colors hover:border-[#111827] hover:bg-[#FAFAFA] disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          Refresh
        </button>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-2.5 border-b border-[#E4E4E7] bg-[#FAFAFA] p-3.5 sm:grid-cols-4">
        <div className="rounded-md border border-[#E4E4E7] bg-white px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#52525B]">
            <span>Total Events</span>
            <Database className="h-3.5 w-3.5 text-[#6B7280]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#111827]">
            {stats.total}
          </div>
        </div>

        <div className="rounded-md border border-[#FECACA] bg-[#FEF2F2]/60 px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#991B1B]">
            <span>Blocked</span>
            <ShieldAlert className="h-3.5 w-3.5 text-[#B91C1C]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#B91C1C]">
            {stats.blocked}
          </div>
        </div>

        <div className="rounded-md border border-[#FDE68A] bg-[#FFFBEB]/60 px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#92400E]">
            <span>HITL Gates</span>
            <Clock className="h-3.5 w-3.5 text-[#B45309]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#B45309]">
            {stats.awaiting_or_hitl}
          </div>
        </div>

        <div className="rounded-md border border-[#E4E4E7] bg-white px-3 py-2">
          <div className="flex items-center justify-between text-[11px] font-medium text-[#52525B]">
            <span>Avg Latency</span>
            <Gauge className="h-3.5 w-3.5 text-[#6B7280]" aria-hidden="true" />
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#111827]">
            {stats.avg_latency_ms.toFixed(2)}
            <span className="ml-0.5 text-xs font-normal text-[#52525B]">ms</span>
          </div>
        </div>
      </div>

      {/* Error Notice */}
      {auditError && (
        <div
          role="alert"
          className="mx-3.5 mt-3 flex items-start gap-2 rounded-md border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs text-[#991B1B]"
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
