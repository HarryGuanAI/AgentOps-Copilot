import {
  AlertTriangle,
  BellRing,
  CheckCircle2,
  Clock3,
  FileText,
  Gauge,
  ShieldCheck,
  SlidersHorizontal
} from "lucide-react";
import type { ReactNode } from "react";

import type { AlertItem, AlertRuleItem, ReportItem } from "@/lib/types/alerts";
import { metricLabel, readableText, reportTypeLabel, riskLabel, statusLabel } from "@/lib/ui-labels";

const severityTone: Record<string, string> = {
  critical: "border-red-200 bg-red-50 text-danger",
  warning: "border-amber-200 bg-amber-50 text-warning",
  info: "border-blue-200 bg-blue-50 text-blue-700"
};

const statusTone: Record<string, string> = {
  open: "border-red-200 bg-red-50 text-danger",
  acknowledged: "border-blue-200 bg-blue-50 text-blue-700",
  resolved: "border-emerald-200 bg-emerald-50 text-success"
};

export function AlertsPage({
  alerts,
  rules,
  reports
}: {
  alerts: AlertItem[];
  rules: AlertRuleItem[];
  reports: ReportItem[];
}) {
  const openAlerts = alerts.filter((alert) => alert.status === "open");
  const criticalAlerts = alerts.filter((alert) => alert.severity === "critical");
  const enabledRules = rules.filter((rule) => rule.enabled);
  const selectedAlert =
    alerts.find((alert) => alert.id === "demo_alert_rag_amount_missing_citation") ?? alerts[0] ?? null;
  const selectedReport =
    reports.find((report) => report.id === "demo_report_shanghai_diagnosis") ?? reports[0] ?? null;

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">告警中心</h1>
          <p className="mt-2 text-sm text-muted">跟踪高风险事件、规则阈值和报告化处理线索。</p>
        </div>
        <div
          className="explainable-card rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft"
          data-hint="这里说明告警中心当前覆盖高风险事件、规则阈值和处理报告的闭环状态。"
        >
          <p className="text-xs text-muted">当前页面状态</p>
          <p className="mt-1 text-sm font-semibold">告警处理闭环</p>
        </div>
      </header>

      <div className="grid grid-cols-4 gap-3">
        <Metric label="待处理告警" value={String(openAlerts.length)} icon={<BellRing className="h-4 w-4" />} description="状态为 open 的告警数量，代表需要运营或开发继续跟进的事项。" />
        <Metric label="紧急告警" value={String(criticalAlerts.length)} icon={<AlertTriangle className="h-4 w-4" />} description="严重级别为 critical 的告警数量，通常需要优先排查。" />
        <Metric label="启用规则" value={String(enabledRules.length)} icon={<SlidersHorizontal className="h-4 w-4" />} description="当前正在运行的告警规则数量，决定系统会监控哪些风险指标。" />
        <Metric label="报告数量" value={String(reports.length)} icon={<FileText className="h-4 w-4" />} description="已生成的诊断或治理报告数量，用于沉淀处理结论。" />
      </div>

      <div
        className="explainable-card rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm leading-6 text-muted shadow-soft"
        data-hint="这里解释告警与高风险运行的区别，避免把风险等级和处理事项混在一起。"
      >
        <p className="font-semibold text-ink">告警不是高风险本身。</p>
        <p className="mt-1">
          高风险运行是评测结果，表示某次 Run 的风险等级较高；告警是规则触发后的处理事项，通常由高风险、失败率、
          幻觉风险、成本异常或延迟异常等条件生成，用来进入人工跟进队列。
        </p>
        <p className="mt-1">
          待处理告警表示状态为 open；紧急告警表示严重级别为 critical；启用规则表示当前正在运行的告警规则。
        </p>
      </div>

      <div
        className="explainable-card rounded-lg border border-line bg-white p-4 text-sm leading-6 shadow-soft"
        data-hint="这里说明告警规则的设置位置，以及当前版本可通过页面查看、通过 API 修改规则。"
      >
        <p className="font-semibold text-ink">规则在哪里设置？</p>
        <p className="mt-1 text-muted">
          告警规则在本页下方的「规则阈值」区域查看。每张规则卡片会展示监控指标、时间窗口、阈值、严重级别和适用范围。
        </p>
        <p className="mt-1 text-muted">
          修改规则入口当前是后端 API：<span className="font-mono text-ink">PATCH /api/v1/alert-rules/{"{rule_id}"}</span>，
          可调整 enabled、thresholds、window_minutes 和 severity。真实接入视图如果显示启用规则为 0，表示当前真实范围还没有正在运行的告警规则。
        </p>
      </div>

      <div className="grid grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)] gap-5">
        <section className="space-y-4">
          <PanelTitle icon={<BellRing className="h-4 w-4" />} title="告警处理队列" />
          <div
            className="explainable-card max-h-[560px] overflow-y-auto rounded-lg border border-line bg-white shadow-soft"
            data-hint="告警处理队列展示最近触发的风险事件、严重级别、处理状态和建议动作。"
          >
            {alerts.map((alert) => (
              <article key={alert.id} className="border-b border-line p-4 last:border-b-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{readableText(alert.title)}</h2>
                    <p className="mt-1 line-clamp-2 text-xs text-muted">{readableText(alert.description)}</p>
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <Badge tone={severityTone[alert.severity]}>{severityText(alert.severity)}</Badge>
                    <Badge tone={statusTone[alert.status]}>{statusText(alert.status)}</Badge>
                  </div>
                </div>
                <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                  <MiniStat label="Agent 名称" value={alert.agent?.name ?? alert.agent_id ?? "-"} />
                  <MiniStat label="规则" value={alert.rule?.name ?? alert.alert_type} />
                  <MiniStat label="触发时间" value={formatDate(alert.created_at)} />
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {alert.suggested_actions.slice(0, 3).map((action) => (
                    <span key={action} className="rounded border border-line bg-slate-50 px-2 py-1 text-xs text-muted">
                      {readableText(action)}
                    </span>
                  ))}
                </div>
              </article>
            ))}
          </div>

          <PanelTitle icon={<SlidersHorizontal className="h-4 w-4" />} title="规则阈值" />
          <div className="grid gap-3">
            {rules.length === 0 ? (
              <div className="rounded-lg border border-line bg-white p-4 text-sm leading-6 text-muted shadow-soft">
                <p className="font-semibold text-ink">当前没有可展示的告警规则。</p>
                <p className="mt-1">
                  真实接入视图会隐藏 Demo 和测试规则；如果需要先看规则样例，可以打开演示功能。生产规则可通过 Alert Rules API
                  创建或调整，后续可在这里补充可视化编辑入口。
                </p>
              </div>
            ) : null}
            {rules.map((rule) => (
              <article
                key={rule.id}
                className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
                data-hint="规则卡片展示触发条件、时间窗口、阈值和适用范围，用于确认告警是否按预期生效。"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{rule.name}</h2>
                    <p className="mt-1 text-xs text-muted">
                      {metricLabel(rule.rule_type)} / {rule.window_minutes} 分钟窗口
                    </p>
                  </div>
                  <Badge tone={rule.enabled ? "border-emerald-200 bg-emerald-50 text-success" : undefined}>
                    {rule.enabled ? statusLabel("enabled") : statusLabel("disabled")}
                  </Badge>
                </div>
                <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                  <MiniStat label="严重级别" value={severityText(rule.severity)} />
                  <MiniStat label="阈值" value={formatThresholds(rule.thresholds)} />
                  <MiniStat label="范围" value={rule.agent?.name ?? "全部 Agent"} />
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="space-y-4">
          <PanelTitle icon={<ShieldCheck className="h-4 w-4" />} title="处理摘要" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="处理摘要聚合当前选中告警的运行、风险、证据来源和可执行处理动作。"
          >
            {selectedAlert ? (
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{readableText(selectedAlert.title)}</h2>
                    <p className="mt-1 text-xs text-muted">{selectedAlert.run?.user_input ?? "未关联运行"}</p>
                  </div>
                  <Badge tone={statusTone[selectedAlert.status]}>{statusText(selectedAlert.status)}</Badge>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                  <MiniStat label="追踪编号" value={selectedAlert.run?.trace_id ?? "-"} />
                  <MiniStat label="总分" value={String(selectedAlert.run?.overall_score ?? "-")} />
                  <MiniStat label="风险等级" value={riskLabel(selectedAlert.run?.risk_level)} />
                  <MiniStat label="证据来源" value={String(selectedAlert.evidence.source ?? "-")} />
                </div>
                <div className="mt-4 grid grid-cols-2 gap-2">
                  <ActionButton icon={<CheckCircle2 className="h-4 w-4" />} label="确认处理" />
                  <ActionButton icon={<Clock3 className="h-4 w-4" />} label="标记解决" />
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted">当前没有告警。</p>
            )}
          </div>

          <PanelTitle icon={<FileText className="h-4 w-4" />} title="关联报告" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="关联报告展示告警相关的诊断结论，方便把问题从发现推进到复盘。"
          >
            {selectedReport ? (
              <article>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{readableText(selectedReport.title)}</h2>
                    <p className="mt-1 text-xs text-muted">
                      {reportTypeLabel(selectedReport.report_type)} / {selectedReport.created_by} / {formatDate(selectedReport.created_at)}
                    </p>
                  </div>
                  <Gauge className="h-4 w-4 text-accent" />
                </div>
                <p className="mt-4 line-clamp-5 whitespace-pre-line text-sm leading-6 text-muted">
                  {readableText(selectedReport.content_markdown.replace(/^#\s*/, ""))}
                </p>
                <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                  <MiniStat label="Agent 名称" value={selectedReport.agent?.name ?? "-"} />
                  <MiniStat label="关联对象" value={selectedReport.run?.id ?? selectedReport.evaluation_job?.id ?? "-"} />
                </div>
              </article>
            ) : (
              <p className="text-sm text-muted">当前没有报告。</p>
            )}
          </div>
        </section>
      </div>
    </section>
  );
}

function Metric({ label, value, icon, description }: { label: string; value: string; icon: ReactNode; description: string }) {
  return (
    <div className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft" data-hint={description}>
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
    <div className="min-w-0 rounded border border-line bg-slate-50 px-3 py-2">
      <p className="text-muted">{label}</p>
      <p className="mt-1 truncate font-semibold" title={value}>
        {value}
      </p>
    </div>
  );
}

function Badge({ children, tone }: { children: ReactNode; tone?: string }) {
  return <span className={`rounded border px-2 py-1 text-xs ${tone ?? "border-line bg-slate-50 text-muted"}`}>{children}</span>;
}

function ActionButton({ icon, label }: { icon: ReactNode; label: string }) {
  return (
    <button className="flex h-9 items-center justify-center gap-2 rounded-md border border-line bg-slate-50 px-3 text-xs font-medium text-ink transition hover:bg-slate-100">
      {icon}
      {label}
    </button>
  );
}

function severityText(value: string) {
  const labels: Record<string, string> = {
    critical: "critical",
    warning: "warning",
    info: "info"
  };
  return riskLabel(labels[value] ?? value);
}

function statusText(value: string) {
  return statusLabel(value);
}

function formatThresholds(thresholds: Record<string, number | string>) {
  return Object.entries(thresholds)
    .map(([key, value]) => `${key}: ${value}`)
    .join(", ");
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(value));
}
