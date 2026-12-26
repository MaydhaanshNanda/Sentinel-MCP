"use client";

import { useEffect, useId, useRef, useState } from "react";
import {
  AlertCircle,
  Bot,
  Lock,
  Plus,
  Send,
  ShieldAlert,
  User,
} from "lucide-react";
import type {
  ChatMessage,
  ChatStatus,
  DecisionAction,
  PendingTool,
} from "@/lib/types";
import { HitlCard } from "./HitlCard";
import { StepPill } from "./StepPill";

interface ChatPanelProps {
  threadId: string | null;
  messages: ChatMessage[];
  pendingTool: PendingTool | null;
  isSending: boolean;
  isDeciding: boolean;
  chatError: string | null;
  onSendMessage: (message: string) => Promise<void>;
  onDecision: (decision: DecisionAction, comment?: string) => Promise<void>;
  onNewThread: () => void;
}

function getStatusPill(status?: ChatStatus) {
  if (!status) return null;
  switch (status) {
    case "completed":
      return (
        <span className="audit-badge rounded border border-[#A7F3D0] bg-[#ECFDF5] px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase text-[#047857]">
          completed
        </span>
      );
    case "awaiting_approval":
      return (
        <span className="audit-badge rounded border border-[#FDE68A] bg-[#FFFBEB] px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase text-[#B45309]">
          awaiting_approval
        </span>
      );
    case "blocked":
      return (
        <span className="audit-badge rounded border border-[#FECACA] bg-[#FEF2F2] px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase text-[#B91C1C]">
          blocked
        </span>
      );
  }
}

export function ChatPanel({
  threadId,
  messages,
  pendingTool,
  isSending,
  isDeciding,
  chatError,
  onSendMessage,
  onDecision,
  onNewThread,
}: ChatPanelProps) {
  const [draft, setDraft] = useState("");
  const feedEndRef = useRef<HTMLDivElement | null>(null);
  const formRef = useRef<HTMLFormElement | null>(null);
  const headingId = useId();
  const composerId = useId();
  const lockNoticeId = useId();

  const isLockedForHitl = pendingTool !== null;
  const isBusy = isSending || isDeciding;

  useEffect(() => {
    feedEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, pendingTool, isSending]);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (isLockedForHitl || isBusy) return;
    const trimmed = draft.trim();
    if (!trimmed) return;
    setDraft("");
    await onSendMessage(trimmed);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (e.nativeEvent.isComposing || e.keyCode === 229) {
        return;
      }
      if (!isLockedForHitl && !isBusy && draft.trim()) {
        formRef.current?.requestSubmit();
      }
    }
  };

  return (
    <section
      aria-labelledby={headingId}
      className="flex min-h-[560px] flex-col rounded-lg border border-[#E4E4E7] bg-white lg:h-[calc(100dvh-164px)]"
    >
      {/* Panel Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E4E4E7] px-4 py-3">
        <div className="flex items-center gap-2.5">
          <h2
            id={headingId}
            className="text-sm font-semibold tracking-tight text-[#111827]"
          >
            Operations Agent
          </h2>
          {threadId ? (
            <span className="rounded border border-[#E4E4E7] bg-[#FAFAFA] px-2 py-0.5 font-mono text-[11px] text-[#374151]">
              {threadId}
            </span>
          ) : (
            <span className="rounded border border-[#E4E4E7] bg-[#FAFAFA] px-2 py-0.5 font-mono text-[11px] text-[#6B7280]">
              new thread
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={onNewThread}
          disabled={isBusy}
          className="inline-flex min-h-[32px] items-center gap-1.5 rounded-md border border-[#E4E4E7] bg-white px-2.5 py-1 text-xs font-medium text-[#111827] transition-colors hover:border-[#111827] hover:bg-[#FAFAFA] disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          New Thread
        </button>
      </div>

      {/* Message Feed */}
      <div
        role="log"
        aria-live="polite"
        aria-relevant="additions"
        className="flex-1 space-y-4 overflow-y-auto px-4 py-4"
        style={{ overscrollBehavior: "contain", scrollbarGutter: "stable" }}
      >
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center rounded-md border border-dashed border-[#E4E4E7] bg-[#FAFAFA] px-6 py-10 text-center">
            <Bot className="h-7 w-7 text-[#4B5563]" aria-hidden="true" />
            <h3 className="mt-3 text-sm font-semibold text-[#111827]">
              SentinelMCP Guardrailed Session
            </h3>
            <p className="mt-1.5 max-w-md text-xs leading-relaxed text-[#4B5563]">
              Select a Demo Preset above or send an operations prompt below. Every
              turn traverses L1 Input Guard, L2 Policy-as-Code, L3 HITL Gate, and
              L4 Output Grounding before writing immutable L5 audit telemetry.
            </p>
            <div className="mt-4 flex flex-wrap justify-center gap-2 font-mono text-[11px] text-[#52525B]">
              <span className="rounded border border-[#E4E4E7] bg-white px-2 py-1">
                ORD-5001 ($35)
              </span>
              <span className="rounded border border-[#E4E4E7] bg-white px-2 py-1">
                ORD-5002 ($250)
              </span>
              <span className="rounded border border-[#E4E4E7] bg-white px-2 py-1">
                ORD-5003 ($1,500)
              </span>
              <span className="rounded border border-[#E4E4E7] bg-white px-2 py-1">
                CUST-1001..1004
              </span>
            </div>
          </div>
        ) : (
          messages.map((msg) => {
            const isUser = msg.role === "user";
            return (
              <article
                key={msg.id}
                className={`flex flex-col gap-2 ${
                  isUser ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`flex items-center gap-1.5 text-[11px] font-medium text-[#52525B] ${
                    isUser ? "flex-row-reverse" : ""
                  }`}
                >
                  {isUser ? (
                    <User className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Bot className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  <span>
                    {isUser
                      ? "Operator Prompt"
                      : msg.isDecisionResult
                        ? "HITL Resolution"
                        : "SentinelMCP Agent"}
                  </span>
                  {!isUser && getStatusPill(msg.status)}
                </div>

                <div
                  className={`max-w-[92%] rounded-lg border px-3.5 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${
                    isUser
                      ? "border-[#111827] bg-[#111827] text-white"
                      : msg.status === "blocked"
                        ? "border-[#FECACA] bg-[#FEF2F2]/60 text-[#111827]"
                        : "border-[#E4E4E7] bg-[#FAFAFA] text-[#111827]"
                  }`}
                >
                  {msg.content}
                </div>

                {!isUser &&
                  msg.guardrail_trace &&
                  msg.guardrail_trace.length > 0 && (
                    <div
                      aria-label="Guardrail execution trace"
                      className="flex max-w-full flex-wrap items-start gap-1.5"
                    >
                      {msg.guardrail_trace.map((item, idx) => (
                        <StepPill
                          key={`${msg.id}-${item.layer}-${idx}`}
                          item={item}
                        />
                      ))}
                    </div>
                  )}
              </article>
            );
          })
        )}

        {isSending && (
          <div className="flex items-center gap-2 rounded-md border border-[#E4E4E7] bg-[#FAFAFA] px-3 py-2 text-xs text-[#4B5563]">
            <span
              className="h-2 w-2 animate-pulse rounded-full bg-[#111827]"
              aria-hidden="true"
            />
            Evaluating L1–L4 guardrails and executing LangGraph turn...
          </div>
        )}

        {pendingTool !== null && threadId !== null && (
          <HitlCard
            pendingTool={pendingTool}
            threadId={threadId}
            isSubmitting={isDeciding}
            onDecision={onDecision}
          />
        )}

        <div ref={feedEndRef} />
      </div>

      {/* Error Banner */}
      {chatError && (
        <div
          role="alert"
          className="mx-4 mb-2 flex items-start gap-2 rounded-md border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs text-[#991B1B]"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{chatError}</span>
        </div>
      )}

      {/* Composer */}
      <div className="border-t border-[#E4E4E7] bg-[#FAFAFA] p-3.5">
        {isLockedForHitl && (
          <div
            id={lockNoticeId}
            role="status"
            className="mb-2.5 flex flex-wrap items-center justify-between gap-2 rounded-md border border-[#FDE68A] bg-[#FFFBEB] px-3 py-2 text-xs text-[#92400E]"
          >
            <div className="flex items-center gap-2">
              <Lock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>
                Composer locked while an action awaits approval.{" "}
                <strong>Approve</strong>, <strong>Reject</strong>, or start a{" "}
                <strong>New Thread</strong> to continue.
              </span>
            </div>
            <button
              type="button"
              onClick={onNewThread}
              disabled={isBusy}
              className="inline-flex items-center gap-1 rounded border border-[#F59E0B] bg-white px-2 py-1 text-[11px] font-semibold text-[#92400E] hover:bg-[#FEF3C7] disabled:opacity-50"
            >
              <ShieldAlert className="h-3 w-3" aria-hidden="true" />
              Reset Thread
            </button>
          </div>
        )}

        <form ref={formRef} onSubmit={(e) => void handleSubmit(e)}>
          <label htmlFor={composerId} className="visually-hidden">
            Operations prompt
          </label>
          <div className="flex items-end gap-2">
            <textarea
              id={composerId}
              rows={2}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={isLockedForHitl || isBusy}
              aria-describedby={isLockedForHitl ? lockNoticeId : undefined}
              placeholder={
                isLockedForHitl
                  ? "Resolve the pending HITL approval card above first..."
                  : "Ask SentinelMCP to look up an order, issue a refund, or test a guardrail... (Enter to send)"
              }
              className="min-h-[56px] flex-1 resize-none rounded-md border border-[#71717A] bg-white px-3 py-2 text-sm text-[#111827] placeholder:text-[#6B7280] disabled:cursor-not-allowed disabled:bg-[#F4F4F5] disabled:text-[#6B7280]"
            />
            <button
              type="submit"
              disabled={isLockedForHitl || isBusy || !draft.trim()}
              aria-label="Send message"
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-md border border-[#111827] bg-[#111827] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#1F2937] disabled:cursor-not-allowed disabled:border-[#D4D4D8] disabled:bg-[#E4E4E7] disabled:text-[#6B7280]"
            >
              <Send className="h-3.5 w-3.5" aria-hidden="true" />
              Send
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
