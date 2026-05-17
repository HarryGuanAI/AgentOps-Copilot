"use client";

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
import { useRouter } from "next/navigation";
import { Suspense } from "react";
import { useEffect, useState } from "react";

import { RunCopilotPanel } from "@/features/copilot/run-copilot-panel";
import { demoModeCookieName } from "@/lib/demo-mode";

const navigation = [
  { label: "总览", href: "/overview", icon: BarChart3 },
  { label: "Agent 管理", href: "/agents", icon: Bot },
  { label: "运行追踪", href: "/runs", icon: Activity },
  { label: "评测中心", href: "/evaluations", icon: ClipboardCheck },
  { label: "告警中心", href: "/alerts", icon: AlertTriangle },
  { label: "诊断助手", href: "/copilot", icon: MessageSquareText }
];

export function WorkbenchShell({ children, demoModeEnabled }: { children: React.ReactNode; demoModeEnabled: boolean }) {
  const router = useRouter();
  const [assistantWidth, setAssistantWidth] = useState(340);
  const [isDemoModeEnabled, setIsDemoModeEnabled] = useState(demoModeEnabled);

  useEffect(() => {
    const savedWidth = window.localStorage.getItem("agentops-assistant-width");
    if (savedWidth) {
      setAssistantWidth(clampAssistantWidth(Number(savedWidth)));
    }
  }, []);

  function startResize(event: React.PointerEvent<HTMLDivElement>) {
    event.preventDefault();
    const startX = event.clientX;
    const startWidth = assistantWidth;

    function handleMove(moveEvent: PointerEvent) {
      const nextWidth = clampAssistantWidth(startWidth + startX - moveEvent.clientX);
      setAssistantWidth(nextWidth);
      window.localStorage.setItem("agentops-assistant-width", String(nextWidth));
    }

    function handleUp() {
      window.removeEventListener("pointermove", handleMove);
      window.removeEventListener("pointerup", handleUp);
    }

    window.addEventListener("pointermove", handleMove);
    window.addEventListener("pointerup", handleUp);
  }

  function toggleDemoMode() {
    const nextMode = !isDemoModeEnabled;
    setIsDemoModeEnabled(nextMode);
    document.cookie = `${demoModeCookieName}=${nextMode ? "on" : "off"}; path=/; max-age=31536000; SameSite=Lax`;
    router.refresh();
  }

  return (
    <main
      className="grid h-screen overflow-hidden bg-canvas text-ink transition-[grid-template-columns] duration-200 ease-out"
      style={{ gridTemplateColumns: `220px minmax(0, 1fr) ${assistantWidth}px` }}
    >
      <aside className="h-screen overflow-y-auto border-r border-line bg-white px-4 py-6">
        <div className="mb-8 flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-lg bg-ink text-white">
            <GitBranch className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold">AgentOps Copilot</p>
            <p className="text-xs text-muted">{isDemoModeEnabled ? "演示与真实混合工作区" : "真实接入工作区"}</p>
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
          <p className="text-xs font-semibold text-muted">演示功能开关</p>
          <p className="mt-2 text-sm font-semibold">{isDemoModeEnabled ? "演示功能已打开" : "演示功能已关闭"}</p>
          <p className="mt-2 text-xs leading-5 text-muted">
            {isDemoModeEnabled
              ? "当前显示 Demo 数据，同时保留真实接入的 Agent 和运行。"
              : "当前只显示真实接入配置和真实 Agent 数据，Demo 数据暂不展示。"}
          </p>
          <button
            type="button"
            onClick={toggleDemoMode}
            className="mt-3 w-full rounded-md bg-ink px-3 py-2 text-xs font-semibold text-white transition hover:bg-ink/90"
          >
            {isDemoModeEnabled ? "关闭演示功能" : "打开演示功能"}
          </button>
          <div className="mt-3 space-y-2 text-sm">
            <div className="rounded-md bg-white px-3 py-2 shadow-sm">
              <p className="text-xs text-muted">数据范围</p>
              <p className="mt-1 font-medium">{isDemoModeEnabled ? "Demo + 真实接入" : "真实接入配置"}</p>
            </div>
            <div className="rounded-md bg-white px-3 py-2 shadow-sm">
              <p className="text-xs text-muted">Agent 范围</p>
              <p className="mt-1 font-medium">{isDemoModeEnabled ? "全部 Agent" : "真实接入 Agent"}</p>
            </div>
          </div>
        </section>
      </aside>

      <section className="min-h-0 min-w-0 overflow-y-auto px-5 py-7">{children}</section>

      <aside className="relative h-screen min-h-0 overflow-hidden border-l border-line bg-white px-4 py-6 transition-[width] duration-200 ease-out">
        <div
          aria-label="拖动左侧边缘可调整宽度"
          title="拖动左侧边缘可调整宽度"
          role="separator"
          tabIndex={0}
          onPointerDown={startResize}
          className="absolute left-0 top-0 h-full w-2 cursor-col-resize bg-transparent transition hover:bg-accent/10"
        />
        <Suspense fallback={<CopilotFallback />}>
          <RunCopilotPanel demoModeEnabled={isDemoModeEnabled} />
        </Suspense>
      </aside>
    </main>
  );
}

function clampAssistantWidth(value: number) {
  if (!Number.isFinite(value)) {
    return 340;
  }
  return Math.min(560, Math.max(300, Math.round(value)));
}

function CopilotFallback() {
  return (
    <div className="rounded-lg border border-line bg-slate-50 p-4">
      <p className="text-sm font-medium">诊断助手</p>
      <p className="mt-2 text-sm leading-6 text-muted">正在准备当前范围的诊断上下文。</p>
    </div>
  );
}
