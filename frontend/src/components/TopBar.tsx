"use client";

import {
  Activity,
  AlertOctagon,
  Clock,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import type { HealthResponse, PresetItem } from "@/lib/types";

interface TopBarProps {
  health: HealthResponse | null;
  healthError: string | null;
  presets: PresetItem[];
  isBusy: boolean;
  onRunPreset: (preset: PresetItem) => Promise<void>;
}

function getOutcomeBadge(outcome: string) {
  switch (outcome) {
    case "completed":
      return {
        label: "Allow",
        classes: "border-[#065F46] bg-[#064E3B]/40 text-[#6EE7B7]",
        Icon: ShieldCheck,
      };
    case "awaiting_approval":
      return {
        label: "HITL",
        classes: "border-[#92400E] bg-[#451A03]/50 text-[#FCD34D]",
        Icon: Clock,
      };
    case "blocked":
    default:
      return {
        label: "Block",
        classes: "border-[#991B1B] bg-[#450A0A]/50 text-[#FCA5A5]",
        Icon: AlertOctagon,
      };
  }
}

export function TopBar({
  health,
  healthError,
  presets,
  isBusy,
  onRunPreset,
}: TopBarProps) {
  const isHealthy = health?.status === "ok";

  return (
    <header className="border-b border-[#27272A] bg-[#111113]">
      <div className="mx-auto flex max-w-[1600px] flex-col gap-3 px-4 py-3.5 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-[#F4F4F5] bg-[#F4F4F5] text-[#09090B]">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-semibold tracking-tight text-[#F4F4F5] sm:text-lg">
                  SentinelMCP
                </h1>
                <span className="rounded border border-[#27272A] bg-[#18181B] px-1.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-wider text-[#A1A1AA]">
                  v2 Guardrail Console
                </span>
              </div>
              <p className="text-xs text-[#A1A1AA]">
                Policy-as-Code, Human-in-the-Loop &amp; Immutable MCP Audit Telemetry
              </p>
            </div>
          </div>

          <div
            role="status"
            aria-live="polite"
            className="flex flex-wrap items-center gap-2"
          >
            {isHealthy ? (
              <>
                <span className="audit-badge inline-flex items-center gap-1.5 rounded-full border border-[#065F46] bg-[#064E3B]/40 px-2.5 py-1 text-xs font-medium text-[#6EE7B7]">
                  <span
                    className="h-2 w-2 rounded-full bg-[#34D399]"
                    aria-hidden="true"
                  />
                  <span>API Online</span>
                  <span className="font-mono text-[11px] opacity-80">
                    db:{health.db} · mcp:{health.mcp}
                  </span>
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-[#27272A] bg-[#18181B] px-2.5 py-1 font-mono text-xs text-[#F4F4F5]">
                  <Activity className="h-3.5 w-3.5 text-[#A1A1AA]" aria-hidden="true" />
                  {health.model}
                </span>
              </>
            ) : (
              <span className="audit-badge inline-flex items-center gap-1.5 rounded-full border border-[#991B1B] bg-[#450A0A]/50 px-2.5 py-1 text-xs font-medium text-[#FCA5A5]">
                <AlertOctagon className="h-3.5 w-3.5" aria-hidden="true" />
                {healthError ? `Offline (${healthError})` : "Checking backend..."}
              </span>
            )}
          </div>
        </div>

        <nav
          aria-label="Demo presets"
          className="flex flex-wrap items-center gap-2 border-t border-[#27272A] pt-2.5"
        >
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-[#A1A1AA]">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Demo Presets
          </span>

          {presets.length > 0 ? (
            <div className="flex flex-wrap items-center gap-2">
              {presets.map((preset) => {
                const badge = getOutcomeBadge(preset.expected_outcome);
                const BadgeIcon = badge.Icon;
                return (
                  <button
                    key={preset.id}
                    type="button"
                    disabled={isBusy}
                    onClick={() => void onRunPreset(preset)}
                    title={preset.description}
                    className="group inline-flex min-h-[34px] items-center gap-2 rounded-md border border-[#27272A] bg-[#18181B] px-2.5 py-1.5 text-left text-xs font-medium text-[#F4F4F5] transition-colors hover:border-[#F4F4F5] hover:bg-[#27272A] disabled:cursor-not-allowed disabled:opacity-55"
                  >
                    <span>{preset.label}</span>
                    <span
                      className={`audit-badge inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${badge.classes}`}
                    >
                      <BadgeIcon className="h-3 w-3" aria-hidden="true" />
                      {badge.label}
                    </span>
                  </button>
                );
              })}
            </div>
          ) : (
            <span className="text-xs text-[#71717A]">
              Connect backend on port 8000 to load interactive presets.
            </span>
          )}
        </nav>
      </div>
    </header>
  );
}
