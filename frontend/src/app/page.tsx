"use client";

import { ChatPanel } from "@/components/ChatPanel";
import { InspectorPanel } from "@/components/InspectorPanel";
import { TopBar } from "@/components/TopBar";
import { useSentinelChat } from "@/hooks/useSentinelChat";

export default function SentinelDashboardPage() {
  const {
    threadId,
    messages,
    pendingTool,
    isSending,
    isDeciding,
    chatError,
    health,
    healthError,
    presets,
    auditLogs,
    auditStats,
    isRefreshingAudit,
    auditError,
    auditFilters,
    sendMessage,
    runPreset,
    decidePendingTool,
    resetThread,
    refreshAuditLogs,
    updateAuditFilter,
    resetAuditFilters,
  } = useSentinelChat();

  return (
    <div className="flex min-h-dvh flex-col bg-[#FAFAFA] text-[#111827]">
      <TopBar
        health={health}
        healthError={healthError}
        presets={presets}
        isBusy={isSending || isDeciding}
        onRunPreset={runPreset}
      />

      <main
        id="main-workspace"
        tabIndex={-1}
        className="mx-auto w-full max-w-[1600px] flex-1 px-4 py-4 sm:px-6"
      >
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <ChatPanel
              threadId={threadId}
              messages={messages}
              pendingTool={pendingTool}
              isSending={isSending}
              isDeciding={isDeciding}
              chatError={chatError}
              onSendMessage={sendMessage}
              onDecision={decidePendingTool}
              onNewThread={resetThread}
            />
          </div>

          <div className="lg:col-span-6">
            <InspectorPanel
              logs={auditLogs}
              stats={auditStats}
              filters={auditFilters}
              isRefreshing={isRefreshingAudit}
              auditError={auditError}
              onRefresh={() => refreshAuditLogs()}
              onFilterChange={updateAuditFilter}
              onResetFilters={resetAuditFilters}
            />
          </div>
        </div>
      </main>
    </div>
  );
}
