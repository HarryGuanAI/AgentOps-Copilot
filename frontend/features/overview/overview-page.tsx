import { Activity, AlertTriangle, BarChart3, Bot, Clock3, Gauge, WalletCards, Zap } from "lucide-react";
import type { ReactNode } from "react";

import type { DashboardOverview } from "@/lib/types/dashboard";
import { agentTypeLabel, objectTypeLabel, riskLabel, statusLabel } from "@/lib/ui-labels";

const riskTone: Record<string, string> = {
  high: "border-red-200 bg-red-50 text-danger",
  critical: "border-red-200 bg-red-50 text-danger",
  medium: "border-amber-200 bg-amber-50 text-warning",
  warning: "border-amber-200 bg-amber-50 text-warning",
  low: "border-emerald-200 bg-emerald-50 text-success",
  open: "border-red-200 bg-red-50 text-danger"
};

export function OverviewPage({ overview }: { overview: DashboardOverview }) {
  const metrics = overview.metrics;
  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">运行健康总览</h1>
          <p className="mt-2 text-sm text-muted">汇总 Demo 工作区的运行质量、风险事件和 Agent 健康状态。</p>
        </div>
        <div className="rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft">
          <p className="text-xs text-muted">Phase 6 状态</p>
          <p className="mt-1 text-sm font-semibold">完整控制台入口</p>
        </div>
      </header>

      <div className="grid grid-cols-4 gap-3">
        <Metric label="总运行数" value={String(metrics.total_runs)} icon={<Activity className="h-4 w-4" />} />
        <Metric label="成功率" value={`${metrics.success_rate}%`} icon={<Gauge className="h-4 w-4" />} />
        <Metric label="平均分" value={String(metrics.average_score)} icon={<BarChart3 className="h-4 w-4" />} />
        <Metric label="高风险运行" value={String(metrics.high_risk_runs)} icon={<AlertTriangle className="h-4 w-4" />} />
        <Metric label="待处理告警" value={String(metrics.open_alerts)} icon={<Zap className="h-4 w-4" />} />
        <Metric label="平均延迟" value={`${metrics.average_latency_ms}ms`} icon={<Clock3 className="h-4 w-4" />} />
        <Metric label="Token" value={String(metrics.total_tokens)} icon={<Bot className="h-4 w-4" />} />
        <Metric label="估算成本" value={`$${metrics.estimated_cost}`} icon={<WalletCards className="h-4 w-4" />} />
      </div>

      <div className="grid grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)] gap-5">
        <section className="space-y-4">
          <PanelTitle icon={<BarChart3 className="h-4 w-4" />} title="风险趋势" />
          <div className="rounded-lg border border-line bg-white p-4 shadow-soft">
            <div className="space-y-3">
              {overview.risk_trends.map((item) => (
                <div key={item.risk_level}>
                  <div className="mb-2 flex items-center justify-between text-xs">
                    <span className="font-medium">{riskLabel(item.risk_level)}</span>
                    <span className="text-muted">
                      {item.run_count} 次运行 / 平均分 {item.average_score}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100">
                    <div
                      className="h-2 rounded-full bg-accent"
                      style={{ width: `${Math.min(100, item.run_count * 8)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <PanelTitle icon={<Bot className="h-4 w-4" />} title="Agent 风险排行" />
          <div className="rounded-lg border border-line bg-white shadow-soft">
            {overview.agent_risk_ranking.map((item) => (
              <article key={item.agent.id} className="border-b border-line p-4 last:border-b-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{item.agent.name}</h2>
                    <p className="mt-1 text-xs text-muted">
                      {agentTypeLabel(item.agent.agent_type)} / {item.agent.environment}
                    </p>
                  </div>
                  <Badge tone={item.high_risk_runs > 0 ? riskTone.high : riskTone.low}>
                    高风险 {item.high_risk_runs}
                  </Badge>
                </div>
                <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                  <MiniStat label="运行次数" value={String(item.total_runs)} />
                  <MiniStat label="待处理告警" value={String(item.open_alerts)} />
                  <MiniStat label="平均分" value={String(item.average_score)} />
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="space-y-4">
          <PanelTitle icon={<AlertTriangle className="h-4 w-4" />} title="最近异常与待处理事项" />
          <div className="rounded-lg border border-line bg-white shadow-soft">
            {overview.recent_issues.map((issue) => (
              <article key={`${issue.object_type}-${issue.object_id}`} className="border-b border-line p-4 last:border-b-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{issue.title}</h2>
                    <p className="mt-1 text-xs text-muted">
                      {issue.agent?.name ?? "未关联 Agent"} / {objectTypeLabel(issue.object_type)} / {formatDate(issue.created_at)}
                    </p>
                  </div>
                  <Badge tone={riskTone[issue.severity] ?? riskTone.medium}>{statusLabel(issue.status)}</Badge>
                </div>
              </article>
            ))}
          </div>
        </section>
      </div>
    </section>
  );
}

function Metric({ label, value, icon }: { label: string; value: string; icon: ReactNode }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4 shadow-soft">
      <div className="flex items-center gap-2 text-muted">
        {icon}
        <span className="text-xs">{label}</span>
      </div>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
    </div>
  );
}

function PanelTitle({ title, icon }: { title: string; icon: ReactNode }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-accent">{icon}</span>
      <h2 className="text-sm font-semibold">{title}</h2>
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-line bg-slate-50 px-3 py-2">
      <p className="text-muted">{label}</p>
      <p className="mt-1 font-semibold">{value}</p>
    </div>
  );
}

function Badge({ children, tone }: { children: ReactNode; tone?: string }) {
  return <span className={`rounded border px-2 py-1 text-xs ${tone ?? "border-line bg-slate-50 text-muted"}`}>{children}</span>;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(value));
}
