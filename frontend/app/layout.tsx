import type { Metadata } from "next";

import "@/styles/globals.css";

export const metadata: Metadata = {
  title: "AgentOps Copilot",
  description: "企业 AI Agent 可观测、自动评测与智能诊断平台"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}

