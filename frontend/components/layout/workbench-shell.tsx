import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  ClipboardCheck,
  GitBranch,
  MessageSquareText
} from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";

import { RunCopilotPanel } from "@/features/copilot/run-copilot-panel";

const navigation = [
  { label: "总览", href: "/overview", icon: BarChart3 },
  { label: "Agent 管理", href: "/agents", icon: Bot },
  { label: "运行追踪", href: "/runs", icon: Activity },
  { label: "评测中心", href: "/evaluations", icon: ClipboardCheck },
  { label: "告警中心", href: "/alerts", icon: AlertTriangle },
  { label: "诊断助手", href: "/copilot", icon: MessageSquareText }
];

export function WorkbenchShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="grid h-screen grid-cols-[220px_minmax(0,1fr)_300px] overflow-hidden bg-canvas text-ink 2xl:grid-cols-[260px_minmax(0,1fr)_360px]">
      <aside className="h-screen overflow-y-auto border-r border-line bg-white px-4 py-6">
        <div className="mb-8 flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-lg bg-ink text-white">
            <GitBranch className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold">AgentOps Copilot</p>
            <p className="text-xs text-muted">演示工作区</p>
          </div>
        </div>

        <nav className="space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className="flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium text-muted transition hover:bg-slate-100 hover:text-ink"
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <section className="mt-8 rounded-lg border border-line bg-slate-50 p-4">
          <p className="text-xs font-semibold text-muted">当前范围（固定）</p>
          <p className="mt-2 text-xs leading-5 text-muted">当前看板使用固定 Demo 数据口径，暂不在这里触发筛选。</p>
          <div className="mt-3 space-y-2 text-sm">
            <div className="rounded-md bg-white px-3 py-2 shadow-sm">
              <p className="text-xs text-muted">数据范围</p>
              <p className="mt-1 font-medium">Demo 数据全量</p>
            </div>
            <div className="rounded-md bg-white px-3 py-2 shadow-sm">
              <p className="text-xs text-muted">Agent 范围</p>
              <p className="mt-1 font-medium">全部 Agent</p>
            </div>
          </div>
        </section>
      </aside>

      <section className="min-h-0 min-w-0 overflow-y-auto px-5 py-7">{children}</section>

      <aside className="h-screen min-h-0 overflow-hidden border-l border-line bg-white px-4 py-6">
        <Suspense fallback={<CopilotFallback />}>
          <RunCopilotPanel />
        </Suspense>
      </aside>
    </main>
  );
}

function CopilotFallback() {
  return (
    <div className="rounded-lg border border-line bg-slate-50 p-4">
      <p className="text-sm font-medium">诊断助手</p>
      <p className="mt-2 text-sm leading-6 text-muted">正在准备当前范围的诊断上下文。</p>
    </div>
  );
}
