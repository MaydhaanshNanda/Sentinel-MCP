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
        classes: "border-[#A7F3D0] bg-[#ECFDF5] text-[#047857]",
        Icon: verdict === "EXECUTED" ? CheckCircle2 : ShieldCheck,
      };
    case "REQUIRE_APPROVAL":
    case "FLAGGED":
      return {
        classes: "border-[#FDE68A] bg-[#FFFBEB] text-[#B45309]",
        Icon: verdict === "REQUIRE_APPROVAL" ? Clock : AlertTriangle,
      };
    case "BLOCK":
    case "REJECTED":
    case "ERROR":
    default:
      return {
        classes: "border-[#FECACA] bg-[#FEF2F2] text-[#B91C1C]",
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
              className="mb-1 block text-[11px] font-medium text-[#4B5563]"
            >
              Search
            </label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#6B7280]"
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
                className="w-full rounded-md border border-[#71717A] bg-white py-1.5 pl-8 pr-2.5 text-xs text-[#111827] placeholder:text-[#6B7280]"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor={verdictId}
              className="mb-1 block text-[11px] font-medium text-[#4B5563]"
            >
              Verdict
            </label>
            <select
              id={verdictId}
              value={filters.verdict}
              onChange={(e) => onFilterChange("verdict", e.target.value)}
              className="w-full rounded-md border border-[#71717A] bg-white px-2.5 py-1.5 text-xs text-[#111827]"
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
              className="mb-1 block text-[11px] font-medium text-[#4B5563]"
            >
              Layer
            </label>
            <select
              id={layerId}
              value={filters.layer}
              onChange={(e) => onFilterChange("layer", e.target.value)}
              className="w-full rounded-md border border-[#71717A] bg-white px-2.5 py-1.5 text-xs text-[#111827]"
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
              className="mb-1 block text-[11px] font-medium text-[#4B5563]"
            >
              Tool
            </label>
            <div className="flex items-center gap-1.5">
              <select
                id={toolId}
                value={filters.tool_name}
                onChange={(e) => onFilterChange("tool_name", e.target.value)}
                className="w-full rounded-md border border-[#71717A] bg-white px-2.5 py-1.5 text-xs text-[#111827]"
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
                  className="inline-flex min-h-[30px] shrink-0 items-center justify-center rounded-md border border-[#E4E4E7] bg-white px-2 text-xs text-[#4B5563] hover:border-[#111827] hover:text-[#111827]"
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
        className="audit-table-region min-h-[260px] flex-1 rounded-md border border-[#E4E4E7] bg-white"
      >
        <table className="audit-table text-left text-xs">
          <caption id={captionId} className="visually-hidden">
            Immutable SentinelMCP guardrail audit log entries
          </caption>
          <thead>
            <tr className="border-b border-[#E4E4E7] text-[11px] font-semibold uppercase tracking-wider text-[#52525B]">
              <th scope="col" className="border-b border-[#E4E4E7] px-3 py-2">
                Time / Thread
              </th>
              <th scope="col" className="border-b border-[#E4E4E7] px-3 py-2">
                Layer
              </th>
              <th scope="col" className="border-b border-[#E4E4E7] px-3 py-2">
                Verdict
              </th>
              <th scope="col" className="border-b border-[#E4E4E7] px-3 py-2">
                Tool &amp; Rule
              </th>
              <th
                scope="col"
                className="border-b border-[#E4E4E7] px-3 py-2 text-right"
              >
                Latency
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F4F4F5]">
            {logs.length === 0 ? (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-10 text-center text-xs text-[#6B7280]"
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
                    className="align-top transition-colors hover:bg-[#FAFAFA]"
                  >
                    <td data-label="Time / Thread" className="px-3 py-2.5">
                      <div className="font-mono text-[11px] text-[#111827]">
                        {formatUtcTime(entry.created_at)}
                      </div>
                      <div className="font-mono text-[10px] text-[#52525B]">
                        {entry.thread_id} · {entry.actor}
                      </div>
                    </td>

                    <td data-label="Layer" className="px-3 py-2.5">
                      <span className="rounded border border-[#E4E4E7] bg-[#FAFAFA] px-1.5 py-0.5 font-mono text-[11px] font-medium text-[#111827]">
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
                        <div className="mt-1 font-mono text-[10px] text-[#52525B]">
                          risk:{entry.risk_level}
                        </div>
                      )}
                    </td>

                    <td data-label="Tool & Rule" className="px-3 py-2.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {entry.tool_name ? (
                          <code className="rounded bg-[#F4F4F5] px-1.5 py-0.5 font-mono text-[11px] font-medium text-[#111827]">
                            {entry.tool_name}
                          </code>
                        ) : (
                          <span className="font-mono text-[11px] text-[#6B7280]">
                            —
                          </span>
                        )}
                        {entry.policy_rule && (
                          <code className="font-mono text-[11px] text-[#4B5563]">
                            {entry.policy_rule}
                          </code>
                        )}
                      </div>
                      {entry.reason && (
                        <p className="mt-1 max-w-md text-[11px] leading-snug text-[#4B5563]">
                          {entry.reason}
                        </p>
                      )}
                    </td>

                    <td
                      data-label="Latency"
                      className="whitespace-nowrap px-3 py-2.5 text-right font-mono text-[11px] text-[#111827]"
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
