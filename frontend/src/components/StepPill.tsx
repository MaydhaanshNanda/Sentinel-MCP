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
          "border-[#065F46] bg-[#064E3B]/35 text-[#6EE7B7] hover:border-[#10B981]",
        badge: "bg-[#064E3B]/70 text-[#A7F3D0]",
        Icon: verdict === "PASS" || verdict === "ALLOW" ? ShieldCheck : CheckCircle2,
      };
    case "REQUIRE_APPROVAL":
    case "FLAGGED":
      return {
        container:
          "border-[#92400E] bg-[#451A03]/40 text-[#FCD34D] hover:border-[#D97706]",
        badge: "bg-[#78350F]/60 text-[#FDE68A]",
        Icon: verdict === "REQUIRE_APPROVAL" ? Clock : AlertTriangle,
      };
    case "BLOCK":
    case "REJECTED":
    case "ERROR":
    default:
      return {
        container:
          "border-[#991B1B] bg-[#450A0A]/40 text-[#FCA5A5] hover:border-[#DC2626]",
        badge: "bg-[#7F1D1D]/60 text-[#FECACA]",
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
        <div className="mt-1 rounded-md border border-[#27272A] bg-[#09090B] px-2.5 py-2 text-xs text-[#D4D4D8] shadow-xs">
          <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[#A1A1AA]">
            <span>risk:{item.risk_level}</span>
            {item.tool_name && <span>tool:{item.tool_name}</span>}
          </div>
          <p className="mt-1 leading-relaxed text-[#F4F4F5]">{item.reason}</p>
        </div>
      )}
    </div>
  );
}
