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
  { label: "Overview", href: "/overview", icon: BarChart3 },
  { label: "Agents", href: "/agents", icon: Bot },
  { label: "Runs", href: "/runs", icon: Activity },
  { label: "Evaluations", href: "/evaluations", icon: ClipboardCheck },
  { label: "Alerts", href: "/alerts", icon: AlertTriangle },
  { label: "Copilot", href: "/copilot", icon: MessageSquareText }
];

export function WorkbenchShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="grid min-h-screen grid-cols-[220px_minmax(0,1fr)_300px] bg-canvas text-ink 2xl:grid-cols-[260px_minmax(0,1fr)_360px]">
      <aside className="border-r border-line bg-white px-4 py-6">
        <div className="mb-8 flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-lg bg-ink text-white">
            <GitBranch className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold">AgentOps Copilot</p>
            <p className="text-xs text-muted">Demo Workspace</p>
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
          <p className="text-xs font-semibold uppercase tracking-wide text-muted">筛选范围</p>
          <div className="mt-3 space-y-2 text-sm">
            <button className="w-full rounded-md bg-white px-3 py-2 text-left shadow-sm">Demo 数据全量</button>
            <button className="w-full rounded-md bg-white px-3 py-2 text-left shadow-sm">全部 Agent</button>
          </div>
        </section>
      </aside>

      <section className="min-w-0 px-5 py-7">{children}</section>

      <aside className="max-h-screen overflow-auto border-l border-line bg-white px-4 py-6">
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
      <p className="text-sm font-medium">Copilot</p>
      <p className="mt-2 text-sm leading-6 text-muted">正在准备当前范围的诊断上下文。</p>
    </div>
  );
}
