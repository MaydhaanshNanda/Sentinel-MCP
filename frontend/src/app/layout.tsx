import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SentinelMCP — Guardrail & Audit Console",
  description:
    "Guardrail trace inspection, human-in-the-loop approval controls, and SQLite MCP audit logs.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-dvh bg-[#09090B] text-[#F4F4F5] antialiased selection:bg-[#F4F4F5] selection:text-[#09090B]">
        <a
          href="#main-workspace"
          className="visually-hidden fixed left-3 top-3 z-50 rounded-md bg-[#F4F4F5] px-3 py-2 text-xs font-medium text-[#09090B] shadow-sm"
        >
          Skip to workspace
        </a>
        {children}
      </body>
    </html>
  );
}
