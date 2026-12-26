"use client";

import { useId } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FilterX,
  Search,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import type { AuditFilterState } from "@/hooks/useSentinelChat";
import type { AuditLogEntry } from "@/lib/types";

interface AuditTableProps {
  logs: AuditLogEntry[];
  filters: AuditFilterState;
  onFilterChange: (key: keyof AuditFilterState, value: string) => void;
  onResetFilters: () => void;
}

const VERDICT_OPTIONS = [
  "",
  "PASS",
  "ALLOW",
  "REQUIRE_APPROVAL",
  "BLOCK",
  "APPROVED",
  "REJECTED",
  "FLAGGED",
  "EXECUTED",
  "ERROR",
];

const LAYER_OPTIONS = [
  "",
  "L1_INPUT",
  "L2_POLICY",
  "L3_HITL",
  "TOOL_EXEC",
  "L4_OUTPUT",
];

const TOOL_OPTIONS = [
  "",
  "get_customer_profile",
  "search_orders",
  "issue_refund",
  "update_account_status",
  "send_customer_email",
];

function getVerdictStyle(verdict: string) {
  switch (verdict) {
    case "PASS":
    case "ALLOW":
    case "APPROVED":
    case "EXECUTED":
      return {
        classes: "border-[#065F46] bg-[#064E3B]/40 text-[#6EE7B7]",
        Icon: verdict === "EXECUTED" ? CheckCircle2 : ShieldCheck,
      };
    case "REQUIRE_APPROVAL":
    case "FLAGGED":
      return {
        classes: "border-[#92400E] bg-[#451A03]/50 text-[#FCD34D]",
        Icon: verdict === "REQUIRE_APPROVAL" ? Clock : AlertTriangle,
      };
    case "BLOCK":
    case "REJECTED":
    case "ERROR":
    default:
      return {
        classes: "border-[#991B1B] bg-[#450A0A]/50 text-[#FCA5A5]",
        Icon: verdict === "BLOCK" ? ShieldAlert : XCircle,
      };
  }
}

function formatUtcTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function AuditTable({
  logs,
  filters,
  onFilterChange,
  onResetFilters,
}: AuditTableProps) {
  const searchId = useId();
  const verdictId = useId();
  const layerId = useId();
  const toolId = useId();
  const captionId = useId();

  const hasActiveFilter = Boolean(
    filters.verdict || filters.layer || filters.tool_name || filters.search
  );

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3">
      {/* Filter Toolbar */}
      <search aria-label="Filter audit logs">
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 xl:grid-cols-4">
          <div>
            <label
              htmlFor={searchId}
              className="mb-1 block text-[11px] font-medium text-[#A1A1AA]"
            >
              Search
            </label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#71717A]"
                aria-hidden="true"
              />
              <input
                id={searchId}
                type="search"
                value={filters.search}
                onChange={(e) => onFilterChange("search", e.target.value)}
                autoCorrect="off"
                autoCapitalize="none"
                spellCheck={false}
                placeholder="Thread, rule, reason..."
                className="w-full rounded-md border border-[#52525B] bg-[#09090B] py-1.5 pl-8 pr-2.5 text-xs text-[#F4F4F5] placeholder:text-[#71717A]"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor={verdictId}
              className="mb-1 block text-[11px] font-medium text-[#A1A1AA]"
            >
              Verdict
            </label>
            <select
              id={verdictId}
              value={filters.verdict}
              onChange={(e) => onFilterChange("verdict", e.target.value)}
              className="w-full rounded-md border border-[#52525B] bg-[#09090B] px-2.5 py-1.5 text-xs text-[#F4F4F5]"
            >
              {VERDICT_OPTIONS.map((opt) => (
                <option key={opt || "all"} value={opt}>
                  {opt || "All verdicts"}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor={layerId}
              className="mb-1 block text-[11px] font-medium text-[#A1A1AA]"
            >
              Layer
            </label>
            <select
              id={layerId}
              value={filters.layer}
              onChange={(e) => onFilterChange("layer", e.target.value)}
              className="w-full rounded-md border border-[#52525B] bg-[#09090B] px-2.5 py-1.5 text-xs text-[#F4F4F5]"
            >
              {LAYER_OPTIONS.map((opt) => (
                <option key={opt || "all"} value={opt}>
                  {opt || "All layers"}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor={toolId}
              className="mb-1 block text-[11px] font-medium text-[#A1A1AA]"
            >
              Tool
            </label>
            <div className="flex items-center gap-1.5">
              <select
                id={toolId}
                value={filters.tool_name}
                onChange={(e) => onFilterChange("tool_name", e.target.value)}
                className="w-full rounded-md border border-[#52525B] bg-[#09090B] px-2.5 py-1.5 text-xs text-[#F4F4F5]"
              >
                {TOOL_OPTIONS.map((opt) => (
                  <option key={opt || "all"} value={opt}>
                    {opt || "All tools"}
                  </option>
                ))}
              </select>

              {hasActiveFilter && (
                <button
                  type="button"
                  onClick={onResetFilters}
                  aria-label="Clear audit filters"
                  title="Clear filters"
                  className="inline-flex min-h-[30px] shrink-0 items-center justify-center rounded-md border border-[#27272A] bg-[#18181B] px-2 text-xs text-[#A1A1AA] hover:border-[#F4F4F5] hover:text-[#F4F4F5]"
                >
                  <FilterX className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              )}
            </div>
          </div>
        </div>
      </search>

      {/* Scrollable Semantic Table */}
      <div
        tabIndex={0}
        role="region"
        aria-labelledby={captionId}
        className="audit-table-region min-h-[260px] flex-1 rounded-md border border-[#27272A] bg-[#111113]"
      >
        <table className="audit-table text-left text-xs">
          <caption id={captionId} className="visually-hidden">
            Immutable SentinelMCP guardrail audit log entries
          </caption>
          <thead>
            <tr className="border-b border-[#27272A] text-[11px] font-semibold uppercase tracking-wider text-[#A1A1AA]">
              <th scope="col" className="border-b border-[#27272A] px-3 py-2">
                Time / Thread
              </th>
              <th scope="col" className="border-b border-[#27272A] px-3 py-2">
                Layer
              </th>
              <th scope="col" className="border-b border-[#27272A] px-3 py-2">
                Verdict
              </th>
              <th scope="col" className="border-b border-[#27272A] px-3 py-2">
                Tool &amp; Rule
              </th>
              <th
                scope="col"
                className="border-b border-[#27272A] px-3 py-2 text-right"
              >
                Latency
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#27272A]">
            {logs.length === 0 ? (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-10 text-center text-xs text-[#71717A]"
                >
                  {hasActiveFilter
                    ? "No audit entries match the current filters."
                    : "No audit events recorded yet. Run a preset or send a prompt to inspect live telemetry."}
                </td>
              </tr>
            ) : (
              logs.map((entry) => {
                const badge = getVerdictStyle(entry.verdict);
                const BadgeIcon = badge.Icon;
                return (
                  <tr
                    key={entry.id}
                    className="align-top transition-colors hover:bg-[#18181B]"
                  >
                    <td data-label="Time / Thread" className="px-3 py-2.5">
                      <div className="font-mono text-[11px] text-[#F4F4F5]">
                        {formatUtcTime(entry.created_at)}
                      </div>
                      <div className="font-mono text-[10px] text-[#A1A1AA]">
                        {entry.thread_id} · {entry.actor}
                      </div>
                    </td>

                    <td data-label="Layer" className="px-3 py-2.5">
                      <span className="rounded border border-[#27272A] bg-[#18181B] px-1.5 py-0.5 font-mono text-[11px] font-medium text-[#F4F4F5]">
                        {entry.layer}
                      </span>
                    </td>

                    <td data-label="Verdict" className="px-3 py-2.5">
                      <span
                        className={`audit-badge inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${badge.classes}`}
                      >
                        <BadgeIcon className="h-3 w-3 shrink-0" aria-hidden="true" />
                        {entry.verdict}
                      </span>
                      {entry.risk_level && (
                        <div className="mt-1 font-mono text-[10px] text-[#A1A1AA]">
                          risk:{entry.risk_level}
                        </div>
                      )}
                    </td>

                    <td data-label="Tool & Rule" className="px-3 py-2.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {entry.tool_name ? (
                          <code className="rounded bg-[#18181B] px-1.5 py-0.5 font-mono text-[11px] font-medium text-[#F4F4F5]">
                            {entry.tool_name}
                          </code>
                        ) : (
                          <span className="font-mono text-[11px] text-[#71717A]">
                            —
                          </span>
                        )}
                        {entry.policy_rule && (
                          <code className="font-mono text-[11px] text-[#A1A1AA]">
                            {entry.policy_rule}
                          </code>
                        )}
                      </div>
                      {entry.reason && (
                        <p className="mt-1 max-w-md text-[11px] leading-snug text-[#A1A1AA]">
                          {entry.reason}
                        </p>
                      )}
                    </td>

                    <td
                      data-label="Latency"
                      className="whitespace-nowrap px-3 py-2.5 text-right font-mono text-[11px] text-[#F4F4F5]"
                    >
                      {entry.latency_ms.toFixed(2)} ms
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
