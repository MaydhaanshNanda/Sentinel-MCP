import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SentinelMCP — AI Agent Guardrail & Governance Console",
  description:
    "Five-layer security guardrail inspection, Human-in-the-Loop approval controls, and immutable MCP audit telemetry.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-dvh bg-[#FAFAFA] text-[#111827] antialiased selection:bg-[#111827] selection:text-white">
        <a
          href="#main-workspace"
          className="visually-hidden fixed left-3 top-3 z-50 rounded-md bg-[#111827] px-3 py-2 text-xs font-medium text-white shadow-sm"
        >
          Skip to workspace
        </a>
        {children}
      </body>
    </html>
  );
}
