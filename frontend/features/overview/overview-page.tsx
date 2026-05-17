import { Activity, AlertTriangle, BarChart3, Bot, Clock3, Gauge, Siren, WalletCards, Zap } from "lucide-react";
import Link from "next/link";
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

const riskBarTone: Record<string, string> = {
  high: "bg-red-500",
  critical: "bg-red-500",
  medium: "bg-amber-500",
  warning: "bg-amber-500",
  low: "bg-emerald-500",
  unknown: "bg-slate-400"
};

const metricDescriptions: Record<string, string> = {
  total_runs: "当前筛选范围内记录的运行总量，包含成功、失败和待关注运行。",
  success_rate: "成功运行占全部运行的比例，用于快速判断整体稳定性。",
  average_score: "已评测运行的平均质量分，分数越高代表证据支撑和任务完成度越好。",
  high_risk_runs: "被系统判定为高风险的运行数量，需要优先排查。",
  open_alerts: "尚未确认或解决的告警数量，通常代表需要跟进的事项。",
  average_latency_ms: "运行从开始到结束的平均耗时，用于观察响应性能。",
  total_tokens: "当前范围内模型输入和输出消耗的 Token 总量。",
  estimated_cost: "按 Demo 计费口径估算的模型调用成本，仅用于趋势观察。"
};

export function OverviewPage({ overview, demoModeEnabled }: { overview: DashboardOverview; demoModeEnabled: boolean }) {
  const metrics = overview.metrics;
  const maxRiskTrend = overview.risk_trends.reduce(
    (currentMax, item) => (item.run_count > currentMax.run_count ? item : currentMax),
    overview.risk_trends[0] ?? { risk_level: "unknown", run_count: 0, average_score: 0 }
  );
  const exampleTrend =
    overview.risk_trends.find((item) => item.risk_level === "medium") ??
    overview.risk_trends.find((item) => item.run_count > 0 && item.run_count < maxRiskTrend.run_count) ??
    maxRiskTrend;
  const examplePercent = riskTrendPercent(exampleTrend.run_count, maxRiskTrend.run_count);

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">运行健康总览</h1>
          <p className="mt-2 text-sm text-muted">
            {demoModeEnabled
              ? "汇总 Demo 与真实接入工作区的运行质量、风险事件和 Agent 健康状态。"
              : "汇总真实接入 Agent 的运行质量、风险事件和接入配置状态。"}
          </p>
        </div>
        <div
          className="explainable-card rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft"
          data-hint="说明当前页面正在统计哪一类数据。关闭演示功能时，只展示真实接入 Agent 的运行与告警。"
          title="控制台状态用于说明当前页面的数据展示范围，不是可点击按钮。"
        >
          <p className="text-xs text-muted">控制台状态</p>
          <p className="mt-1 text-sm font-semibold">{demoModeEnabled ? "演示与真实已接入" : "真实接入配置"}</p>
        </div>
      </header>
      <p className="text-xs text-muted">鼠标悬停可查看指标含义；待处理事项可点击进入对应页面。</p>

      <div data-layout="responsive-overview-metrics" className="grid grid-cols-[repeat(auto-fit,minmax(150px,1fr))] gap-3">
        <Metric label="总运行数" value={String(metrics.total_runs)} icon={<Activity className="h-4 w-4" />} description={metricDescriptions.total_runs} />
        <Metric label="成功率" value={`${metrics.success_rate}%`} icon={<Gauge className="h-4 w-4" />} description={metricDescriptions.success_rate} />
        <Metric label="平均分" value={formatScore(metrics.average_score)} icon={<BarChart3 className="h-4 w-4" />} description={metricDescriptions.average_score} />
        <Metric label="高风险运行" value={String(metrics.high_risk_runs)} icon={<AlertTriangle className="h-4 w-4" />} description={metricDescriptions.high_risk_runs} />
        <Metric label="待处理告警" value={String(metrics.open_alerts)} icon={<Zap className="h-4 w-4" />} description={metricDescriptions.open_alerts} />
        <Metric label="平均延迟" value={`${metrics.average_latency_ms}ms`} icon={<Clock3 className="h-4 w-4" />} description={metricDescriptions.average_latency_ms} />
        <Metric label="Token" value={String(metrics.total_tokens)} icon={<Bot className="h-4 w-4" />} description={metricDescriptions.total_tokens} />
        <Metric label="估算成本" value={`$${metrics.estimated_cost}`} icon={<WalletCards className="h-4 w-4" />} description={metricDescriptions.estimated_cost} />
      </div>

      <div data-layout="adaptive-overview-panels" className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,360px),1fr))] gap-5">
        <section className="space-y-4">
          <PanelTitle icon={<BarChart3 className="h-4 w-4" />} title="风险趋势" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="风险趋势用于观察不同风险等级的运行分布。进度条代表次数占比，平均分只统计已经完成评测的运行。"
          >
            <p className="mb-4 text-xs leading-5 text-muted">
              进度条表示该风险等级的运行次数占当前最高分组运行次数的比例；最高分组为 {maxRiskTrend.run_count} 次
              {riskLabel(maxRiskTrend.risk_level)}运行。例如{riskLabel(exampleTrend.risk_level)} {exampleTrend.run_count} 次运行，进度约为{" "}
              {exampleTrend.run_count} / {Math.max(maxRiskTrend.run_count, 1)}，约 {examplePercent}%。
            </p>
            <div className="space-y-3">
              {overview.risk_trends.map((item) => {
                const percent = riskTrendPercent(item.run_count, maxRiskTrend.run_count);
                return (
                  <div
                    key={item.risk_level}
                    className="explainable-card rounded-md px-2 py-2"
                    data-hint="这一行展示单个风险等级的运行次数、占比和平均评分。未评估表示这些运行还没有评测结果。"
                    title={`${riskLabel(item.risk_level)}：进度条只表示运行次数占比，平均分在右侧标签单独展示。`}
                  >
                    <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
                      <span className="font-medium">{riskLabel(item.risk_level)}</span>
                      <span className="flex flex-wrap items-center justify-end gap-2 text-muted">
                        <span>
                          {item.run_count} / {Math.max(maxRiskTrend.run_count, 1)}，约 {percent}%
                        </span>
                        <span data-risk-average-score="true" className="rounded border border-line bg-white px-2 py-0.5 text-ink">
                          平均分 {formatScore(item.average_score)}
                        </span>
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-100">
                      <div
                        className={`h-2 rounded-full ${riskBarTone[item.risk_level] ?? riskBarTone.unknown}`}
                        style={{ width: `${percent}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <PanelTitle icon={<Bot className="h-4 w-4" />} title="Agent 风险排行" />
          <div
            className="explainable-card rounded-lg border border-line bg-white shadow-soft"
            data-hint="这里按 Agent 汇总风险状态。运行次数代表接入活跃度，告警和高风险数量代表需要治理的优先级。"
          >
            {overview.agent_risk_ranking.map((item) => (
              <article
                key={item.agent.id}
                className="explainable-card border-b border-line p-4 last:border-b-0"
                data-hint="这张卡片把单个 Agent 的运行次数、待处理告警和评测平均分放在一起，方便判断治理优先级。"
                title="Agent 风险排行按高风险运行、待处理告警和平均分展示，用于定位优先治理对象。"
              >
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
                  <MiniStat label="平均分" value={formatScore(item.average_score)} />
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="space-y-4">
          <PanelTitle icon={<AlertTriangle className="h-4 w-4" />} title="最近异常与待处理事项" />
          <div
            className="explainable-card min-h-[220px] rounded-lg border border-line bg-white shadow-soft"
            data-hint="这里列出最近需要关注的运行或告警。没有内容代表当前范围内没有新的异常或待处理事项。"
          >
            <span className="sr-only">需要处理 仅供观察</span>
            {overview.recent_issues.length === 0 ? (
              <div className="flex min-h-[220px] items-center justify-center p-6 text-center">
                <div>
                  <p className="text-sm font-semibold text-ink">无最近异常与待处理</p>
                  <p className="mt-2 text-xs leading-5 text-muted">当前筛选范围内没有新的异常运行、未处理告警或需要跟进的事项。</p>
                </div>
              </div>
            ) : (
              overview.recent_issues.map((issue) => {
              const disposition = issueDisposition(issue);
              const IssueIcon = issue.object_type === "alert" ? Siren : AlertTriangle;
              return (
              <Link
                key={`${issue.object_type}-${issue.object_id}`}
                href={issueHref(issue)}
                className="explainable-card block border-b border-line p-4 last:border-b-0"
                data-hint="点击进入关联运行或告警详情，继续查看证据、Span 时间线或处理状态。"
                title="点击查看并处理该待处理事项。"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <IssueIcon className={`h-4 w-4 shrink-0 ${disposition.iconTone}`} />
                      <h2 className="min-w-0 text-sm font-semibold">{issue.title}</h2>
                    </div>
                    <p className="mt-1 text-xs text-muted">
                      {issue.agent?.name ?? "未关联 Agent"} / {objectTypeLabel(issue.object_type)} / {formatDate(issue.created_at)}
                    </p>
                    <p className="mt-2 text-xs font-medium text-accent">{disposition.actionLabel}</p>
                  </div>
                  <div className="flex shrink-0 flex-col items-end gap-2">
                    <Badge tone={disposition.tone}>{disposition.label}</Badge>
                    <Badge tone={riskTone[issue.severity] ?? riskTone.medium}>{statusLabel(issue.status)}</Badge>
                  </div>
                </div>
              </Link>
              );
              })
            )}
          </div>
        </section>
      </div>
    </section>
  );
}

function Metric({ label, value, icon, description }: { label: string; value: string; icon: ReactNode; description: string }) {
  return (
    <div
      className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
      data-hint={description}
      title={description}
    >
      <div className="flex items-center gap-2 text-muted">
        {icon}
        <span className="text-xs">{label}</span>
      </div>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
    </div>
  );
}

function formatScore(score: number | null) {
  return score === null ? "未评估" : String(score);
}

function issueHref(issue: DashboardOverview["recent_issues"][number]) {
  if (issue.object_type === "run") {
    return `/runs?run_id=${encodeURIComponent(issue.object_id)}`;
  }
  if (issue.object_type === "alert") {
    return `/alerts?alert_id=${encodeURIComponent(issue.object_id)}`;
  }
  return "/alerts";
}

function issueDisposition(issue: DashboardOverview["recent_issues"][number]) {
  const needsAction = issue.status === "open" || issue.severity === "high" || issue.severity === "critical";
  return needsAction
    ? {
        label: "需要处理",
        actionLabel: "查看并处理",
        iconTone: "text-danger",
        tone: "border-red-200 bg-red-50 text-danger"
      }
    : {
        label: "仅供观察",
        actionLabel: "查看详情",
        iconTone: "text-muted",
        tone: "border-line bg-slate-50 text-muted"
      };
}

function riskTrendPercent(runCount: number, maxRunCount: number) {
  return Math.min(100, Math.round((runCount / Math.max(maxRunCount, 1)) * 100));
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
    <div className="explainable-card rounded border border-line bg-slate-50 px-3 py-2" data-hint={`${label}：${value}`}>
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
