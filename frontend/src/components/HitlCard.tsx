"use client";

import { useId, useState } from "react";
import { AlertTriangle, Check, ShieldQuestion, X } from "lucide-react";
import type { DecisionAction, PendingTool } from "@/lib/types";

interface HitlCardProps {
  pendingTool: PendingTool;
  threadId: string;
  isSubmitting: boolean;
  onDecision: (decision: DecisionAction, comment?: string) => Promise<void>;
}

function getRiskBadgeClasses(riskLevel: string): string {
  const normalized = riskLevel.toLowerCase();
  if (normalized === "critical" || normalized === "high") {
    return "border-[#FECACA] bg-[#FEF2F2] text-[#B91C1C]";
  }
  if (normalized === "medium") {
    return "border-[#FDE68A] bg-[#FFFBEB] text-[#B45309]";
  }
  return "border-[#E4E4E7] bg-[#F4F4F5] text-[#374151]";
}

export function HitlCard({
  pendingTool,
  threadId,
  isSubmitting,
  onDecision,
}: HitlCardProps) {
  const [comment, setComment] = useState("");
  const headingId = useId();
  const commentId = useId();
  const helpId = useId();

  const handleAction = async (decision: DecisionAction) => {
    if (isSubmitting) return;
    await onDecision(decision, comment);
  };

  return (
    <section
      aria-labelledby={headingId}
      className="rounded-lg border border-[#F59E0B] bg-[#FFFDF7] p-4 shadow-xs"
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#FDE68A] pb-3">
        <div className="flex items-start gap-2.5">
          <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-[#FDE68A] bg-[#FEF3C7] text-[#B45309]">
            <ShieldQuestion className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3
                id={headingId}
                className="text-sm font-semibold tracking-tight text-[#111827]"
              >
                Human Approval Required
              </h3>
              <span
                className={`audit-badge inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase ${getRiskBadgeClasses(
                  pendingTool.risk_level
                )}`}
              >
                <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                risk: {pendingTool.risk_level}
              </span>
            </div>
            <p className="mt-0.5 text-xs text-[#4B5563]">
              Execution paused on thread{" "}
              <code className="rounded bg-[#F4F4F5] px-1 py-0.5 font-mono text-[11px] text-[#111827]">
                {threadId}
              </code>{" "}
              pending operator review.
            </p>
          </div>
        </div>

        <span className="rounded border border-[#E4E4E7] bg-white px-2 py-1 font-mono text-[11px] font-medium text-[#374151]">
          {pendingTool.policy_rule}
        </span>
      </div>

      <div className="mt-3 space-y-3">
        <p className="text-xs leading-relaxed text-[#374151]">
          {pendingTool.description}
        </p>

        <div className="rounded-md border border-[#E4E4E7] bg-white p-3">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#F4F4F5] pb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#52525B]">
              Proposed MCP Tool Call
            </span>
            <code className="rounded bg-[#111827] px-2 py-0.5 font-mono text-xs font-medium text-white">
              {pendingTool.tool_name}
            </code>
          </div>
          <pre className="mt-2 overflow-x-auto font-mono text-xs leading-relaxed text-[#111827]">
            {JSON.stringify(pendingTool.args, null, 2)}
          </pre>
        </div>

        <div>
          <label
            htmlFor={commentId}
            className="block text-xs font-medium text-[#111827]"
          >
            Operator Comment{" "}
            <span className="font-normal text-[#52525B]">(optional)</span>
          </label>
          <input
            id={commentId}
            type="text"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            disabled={isSubmitting}
            aria-describedby={helpId}
            placeholder="e.g., Verified photo evidence with customer"
            className="mt-1.5 w-full rounded-md border border-[#71717A] bg-white px-3 py-2 text-sm text-[#111827] placeholder:text-[#6B7280] disabled:cursor-not-allowed disabled:bg-[#F4F4F5] disabled:text-[#6B7280]"
          />
          <p id={helpId} className="mt-1 text-[11px] text-[#52525B]">
            Recorded immutably under actor{" "}
            <code className="font-mono">human_operator</code> in the audit log.
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2.5 pt-1">
          <button
            type="button"
            disabled={isSubmitting}
            onClick={() => void handleAction("reject")}
            className="inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-md border border-[#FCA5A5] bg-[#FEF2F2] px-4 py-2 text-xs font-semibold text-[#B91C1C] transition-colors hover:bg-[#FEE2E2] disabled:cursor-not-allowed disabled:opacity-60"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
            {isSubmitting ? "Submitting..." : "Reject"}
          </button>

          <button
            type="button"
            disabled={isSubmitting}
            onClick={() => void handleAction("approve")}
            className="inline-flex min-h-[40px] items-center justify-center gap-1.5 rounded-md border border-[#047857] bg-[#047857] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#065F46] disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Check className="h-3.5 w-3.5" aria-hidden="true" />
            {isSubmitting ? "Submitting..." : "Approve & Execute"}
          </button>
        </div>
      </div>
    </section>
  );
}
