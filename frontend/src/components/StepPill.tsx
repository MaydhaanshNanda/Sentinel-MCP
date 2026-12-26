"use client";

import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import type { GuardrailTraceItem } from "@/lib/types";

interface StepPillProps {
  item: GuardrailTraceItem;
}

const LAYER_SHORT_LABELS: Record<string, string> = {
  L1_INPUT: "L1 Input",
  L2_POLICY: "L2 Policy",
  L3_HITL: "L3 HITL",
  L4_OUTPUT: "L4 Output",
  TOOL_EXEC: "Tool Exec",
};

function getVerdictTheme(verdict: string) {
  switch (verdict) {
    case "PASS":
    case "ALLOW":
    case "APPROVED":
    case "EXECUTED":
      return {
        container:
          "border-[#A7F3D0] bg-[#ECFDF5] text-[#065F46] hover:border-[#6EE7B7]",
        badge: "bg-[#D1FAE5] text-[#047857]",
        Icon: verdict === "PASS" || verdict === "ALLOW" ? ShieldCheck : CheckCircle2,
      };
    case "REQUIRE_APPROVAL":
    case "FLAGGED":
      return {
        container:
          "border-[#FDE68A] bg-[#FFFBEB] text-[#92400E] hover:border-[#FCD34D]",
        badge: "bg-[#FEF3C7] text-[#B45309]",
        Icon: verdict === "REQUIRE_APPROVAL" ? Clock : AlertTriangle,
      };
    case "BLOCK":
    case "REJECTED":
    case "ERROR":
    default:
      return {
        container:
          "border-[#FECACA] bg-[#FEF2F2] text-[#991B1B] hover:border-[#FCA5A5]",
        badge: "bg-[#FEE2E2] text-[#B91C1C]",
        Icon: verdict === "BLOCK" ? ShieldAlert : XCircle,
      };
  }
}

export function StepPill({ item }: StepPillProps) {
  const [expanded, setExpanded] = useState(false);
  const { container, badge, Icon } = getVerdictTheme(item.verdict);
  const layerLabel = LAYER_SHORT_LABELS[item.layer] ?? item.layer;

  return (
    <div className="inline-flex max-w-full flex-col">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        aria-expanded={expanded}
        className={`audit-badge inline-flex min-h-[28px] items-center gap-1.5 rounded-md border px-2 py-1 text-left text-xs transition-colors ${container}`}
      >
        <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span className="font-semibold tracking-tight">{layerLabel}</span>
        <span
          className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider ${badge}`}
        >
          {item.verdict}
        </span>
        {item.policy_rule && (
          <span className="font-mono text-[11px] opacity-90">
            {item.policy_rule}
          </span>
        )}
        <span className="font-mono text-[11px] opacity-75">
          {item.latency_ms.toFixed(2)}ms
        </span>
        {expanded ? (
          <ChevronUp className="h-3 w-3 shrink-0 opacity-70" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-3 w-3 shrink-0 opacity-70" aria-hidden="true" />
        )}
      </button>

      {expanded && (
        <div className="mt-1 rounded-md border border-[#E4E4E7] bg-white px-2.5 py-2 text-xs text-[#374151] shadow-xs">
          <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[#4B5563]">
            <span>risk:{item.risk_level}</span>
            {item.tool_name && <span>tool:{item.tool_name}</span>}
          </div>
          <p className="mt-1 leading-relaxed text-[#111827]">{item.reason}</p>
        </div>
      )}
    </div>
  );
}
