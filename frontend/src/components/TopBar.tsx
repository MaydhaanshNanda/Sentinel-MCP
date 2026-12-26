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
        classes: "border-[#A7F3D0] bg-[#ECFDF5] text-[#047857]",
        Icon: ShieldCheck,
      };
    case "awaiting_approval":
      return {
        label: "HITL",
        classes: "border-[#FDE68A] bg-[#FFFBEB] text-[#B45309]",
        Icon: Clock,
      };
    case "blocked":
    default:
      return {
        label: "Block",
        classes: "border-[#FECACA] bg-[#FEF2F2] text-[#B91C1C]",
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
    <header className="border-b border-[#E4E4E7] bg-white">
      <div className="mx-auto flex max-w-[1600px] flex-col gap-3 px-4 py-3.5 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-[#111827] bg-[#111827] text-white">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-semibold tracking-tight text-[#111827] sm:text-lg">
                  SentinelMCP
                </h1>
                <span className="rounded border border-[#E4E4E7] bg-[#FAFAFA] px-1.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-wider text-[#4B5563]">
                  v2 Guardrail Console
                </span>
              </div>
              <p className="text-xs text-[#4B5563]">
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
                <span className="audit-badge inline-flex items-center gap-1.5 rounded-full border border-[#A7F3D0] bg-[#ECFDF5] px-2.5 py-1 text-xs font-medium text-[#047857]">
                  <span
                    className="h-2 w-2 rounded-full bg-[#059669]"
                    aria-hidden="true"
                  />
                  <span>API Online</span>
                  <span className="font-mono text-[11px] opacity-80">
                    db:{health.db} · mcp:{health.mcp}
                  </span>
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-[#E4E4E7] bg-[#FAFAFA] px-2.5 py-1 font-mono text-xs text-[#111827]">
                  <Activity className="h-3.5 w-3.5 text-[#4B5563]" aria-hidden="true" />
                  {health.model}
                </span>
              </>
            ) : (
              <span className="audit-badge inline-flex items-center gap-1.5 rounded-full border border-[#FECACA] bg-[#FEF2F2] px-2.5 py-1 text-xs font-medium text-[#B91C1C]">
                <AlertOctagon className="h-3.5 w-3.5" aria-hidden="true" />
                {healthError ? `Offline (${healthError})` : "Checking backend..."}
              </span>
            )}
          </div>
        </div>

        <nav
          aria-label="Demo presets"
          className="flex flex-wrap items-center gap-2 border-t border-[#F4F4F5] pt-2.5"
        >
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-[#52525B]">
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
                    className="group inline-flex min-h-[34px] items-center gap-2 rounded-md border border-[#E4E4E7] bg-[#FAFAFA] px-2.5 py-1.5 text-left text-xs font-medium text-[#111827] transition-colors hover:border-[#111827] hover:bg-white disabled:cursor-not-allowed disabled:opacity-55"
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
            <span className="text-xs text-[#6B7280]">
              Connect backend on port 8000 to load interactive presets.
            </span>
          )}
        </nav>
      </div>
    </header>
  );
}
