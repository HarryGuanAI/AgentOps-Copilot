import { AlertTriangle, BarChart3, ClipboardCheck, Database, FileText, PlayCircle } from "lucide-react";
import type { ReactNode } from "react";

import type {
  DatasetCaseItem,
  DatasetItem,
  EvaluationCaseResultItem,
  EvaluationJobItem
} from "@/lib/types/evaluations";
import type { ReportItem } from "@/lib/types/reports";
import {
  agentTypeLabel,
  metricLabel,
  readableText,
  reportTypeLabel,
  riskLabel,
  sourceLabel,
  statusLabel
} from "@/lib/ui-labels";

const riskTone: Record<string, string> = {
  high: "border-red-200 bg-red-50 text-danger",
  medium: "border-amber-200 bg-amber-50 text-warning",
  low: "border-emerald-200 bg-emerald-50 text-success"
};

const statusTone: Record<string, string> = {
  completed: "border-emerald-200 bg-emerald-50 text-success",
  running: "border-blue-200 bg-blue-50 text-blue-700",
  queued: "border-slate-200 bg-slate-50 text-muted",
  failed: "border-red-200 bg-red-50 text-danger",
  passed: "border-emerald-200 bg-emerald-50 text-success"
};

export function EvaluationsPage({
  datasets,
  cases,
  jobs,
  selectedJob,
  caseResults,
  reports
}: {
  datasets: DatasetItem[];
  cases: DatasetCaseItem[];
  jobs: EvaluationJobItem[];
  selectedJob: EvaluationJobItem | null;
  caseResults: EvaluationCaseResultItem[];
  reports: ReportItem[];
}) {
  const totalCases = datasets.reduce((sum, dataset) => sum + dataset.case_count, 0);
  const completedJobs = jobs.filter((job) => job.status === "completed");
  const averageScore =
    completedJobs.length > 0
      ? Math.round(
          completedJobs.reduce((sum, job) => sum + Number(job.average_score ?? 0), 0) / completedJobs.length
        )
      : 0;
  const failedCaseCount = completedJobs.reduce((sum, job) => sum + job.failed_case_count, 0);

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">评测中心</h1>
          <p className="mt-2 text-sm text-muted">管理数据集、评测任务和样本级结果。</p>
        </div>
        <div
          className="explainable-card rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft"
          data-hint="这里说明评测中心当前覆盖数据集、样本和评测任务的闭环状态。"
        >
          <p className="text-xs text-muted">当前页面状态</p>
          <p className="mt-1 text-sm font-semibold">运行与数据集评测闭环</p>
        </div>
      </header>

      <div className="grid grid-cols-4 gap-3">
        <Metric label="数据集" value={String(datasets.length)} icon={<Database className="h-4 w-4" />} description="用于评测 Agent 的问题集合数量，通常来自真实高风险运行或人工维护样本。" />
        <Metric label="样本数" value={String(totalCases)} icon={<FileText className="h-4 w-4" />} description="所有数据集中累计的测试样本数量，用于衡量评测覆盖面。" />
        <Metric label="评测任务" value={String(jobs.length)} icon={<PlayCircle className="h-4 w-4" />} description="已创建的评测执行任务数量，可用于对比不同 Agent 版本的质量。" />
        <Metric label="平均分" value={String(averageScore)} icon={<BarChart3 className="h-4 w-4" />} description="已完成评测任务的平均得分，用于观察整体质量趋势。" />
      </div>

      <div className="grid grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)] gap-5">
        <section className="space-y-4">
          <PanelTitle icon={<Database className="h-4 w-4" />} title="数据集" />
          <div className="max-h-[360px] space-y-3 overflow-y-auto pr-1">
            {datasets.map((dataset) => (
              <article
                key={dataset.id}
                className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
                data-hint="数据集卡片展示评测样本来源、数量和更新时间，帮助判断评测覆盖是否充分。"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{dataset.name}</h2>
                    <p className="mt-1 text-xs text-muted">{readableText(dataset.description) || "暂无描述"}</p>
                  </div>
                  <Badge>{agentTypeLabel(dataset.agent_type)}</Badge>
                </div>
                <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                  <MiniStat label="样本" value={String(dataset.case_count)} />
                  <MiniStat label="来源" value={sourceLabel(String(dataset.metadata.source ?? "custom"))} />
                  <MiniStat label="更新时间" value={formatDate(dataset.updated_at)} />
                </div>
              </article>
            ))}
          </div>

          <PanelTitle icon={<FileText className="h-4 w-4" />} title="样本库" />
          <div
            className="explainable-card max-h-[420px] overflow-y-auto rounded-lg border border-line bg-white shadow-soft"
            data-hint="样本库展示参与评测的具体问题、期望行为和标签，方便追溯样本来源。"
          >
            {cases.slice(0, 6).map((item) => (
              <div key={item.id} className="border-b border-line p-4 last:border-b-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-sm font-medium">{readableText(String(item.input_payload.question ?? "未命名样本"))}</p>
                    <p className="mt-1 line-clamp-2 text-xs text-muted">{readableText(item.expected_behavior)}</p>
                  </div>
                  {item.source_run_id ? <Badge>来自运行</Badge> : <Badge>手动创建</Badge>}
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {item.tags.slice(0, 4).map((tag) => (
                    <span key={tag} className="rounded border border-line px-2 py-1 text-xs text-muted">
                      {tag}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-4">
          <PanelTitle icon={<ClipboardCheck className="h-4 w-4" />} title="评测任务" />
          <div
            className="explainable-card max-h-[420px] overflow-y-auto rounded-lg border border-line bg-white shadow-soft"
            data-hint="评测任务记录每次评测执行，包含数据集、Agent、版本、状态和通过情况。"
          >
            {jobs.slice(0, 6).map((job) => (
              <div key={job.id} className="border-b border-line p-4 last:border-b-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{job.name}</h2>
                    <p className="mt-1 text-xs text-muted">
                      {job.dataset.name} / {job.agent.name} / {job.agent_version?.version ?? "unknown"}
                    </p>
                  </div>
                  <StatusBadge status={job.status} />
                </div>
                <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                  <MiniStat label="通过率" value={job.pass_rate ? `${job.pass_rate}%` : "-"} />
                  <MiniStat label="平均分" value={job.average_score ?? "-"} />
                  <MiniStat label="失败样本" value={String(job.failed_case_count)} />
                </div>
              </div>
            ))}
          </div>

          <PanelTitle icon={<AlertTriangle className="h-4 w-4" />} title="样本级结果" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="样本级结果展示每个测试样本的裁判结论、风险等级和关键指标。"
          >
            {selectedJob ? (
              <div className="mb-4 flex items-center justify-between gap-3">
                <div>
                  <h2 className="text-sm font-semibold">{selectedJob.name}</h2>
                  <p className="mt-1 text-xs text-muted">
                    失败样本 {failedCaseCount} 个，当前展示 {caseResults.length} 条样本级结果。
                  </p>
                </div>
                    <Badge>{selectedJob.trigger_type === "manual" ? "手动触发" : selectedJob.trigger_type}</Badge>
              </div>
            ) : null}
            <div className="space-y-3">
              {caseResults.map((result) => (
                <article key={result.id} className="rounded border border-line p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium">
                        {readableText(String(result.dataset_case.input_payload.question ?? result.dataset_case_id))}
                      </p>
                      <p className="mt-1 text-xs text-muted">{readableText(String(result.judge_output.summary ?? "暂无裁判摘要"))}</p>
                    </div>
                    <RiskBadge risk={result.risk_level} />
                  </div>
                  <div className="mt-3 grid grid-cols-4 gap-2 text-xs">
                    <MiniStat label="状态" value={statusLabel(result.status)} />
                    <MiniStat label="分数" value={String(result.score)} />
                    <MiniStat label={metricLabel("groundedness")} value={String(result.metrics.groundedness ?? "-")} />
                    <MiniStat label={metricLabel("hallucination_risk")} value={String(result.metrics.hallucination_risk ?? "-")} />
                  </div>
                </article>
              ))}
              {caseResults.length === 0 ? <p className="text-sm text-muted">当前任务还没有样本级结果。</p> : null}
            </div>
          </div>

          <PanelTitle icon={<FileText className="h-4 w-4" />} title="报告" />
          <div
            className="explainable-card rounded-lg border border-line bg-white shadow-soft"
            data-hint="报告区保存由评测或诊断生成的结论摘要，方便后续复盘和治理。"
          >
            {reports.slice(0, 4).map((report) => (
              <article key={report.id} className="border-b border-line p-4 last:border-b-0">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{readableText(report.title)}</h2>
                    <p className="mt-1 text-xs text-muted">
                      {reportTypeLabel(report.report_type)} / {report.agent?.name ?? "全局"} / {formatDate(report.created_at)}
                    </p>
                  </div>
                  <Badge>{report.created_by}</Badge>
                </div>
                <p className="mt-3 line-clamp-2 text-xs leading-5 text-muted">{readableText(report.content_markdown.replace(/^#\s*/, ""))}</p>
              </article>
            ))}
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
    <div className="rounded border border-line bg-slate-50 px-3 py-2">
      <p className="text-muted">{label}</p>
      <p className="mt-1 font-semibold">{value}</p>
    </div>
  );
}

function Badge({ children }: { children: ReactNode }) {
  return <span className="rounded border border-line bg-slate-50 px-2 py-1 text-xs text-muted">{children}</span>;
}

function StatusBadge({ status }: { status: string }) {
  return <span className={`rounded border px-2 py-1 text-xs ${statusTone[status] ?? statusTone.queued}`}>{statusLabel(status)}</span>;
}

function RiskBadge({ risk }: { risk: string }) {
  return <span className={`rounded border px-2 py-1 text-xs ${riskTone[risk] ?? riskTone.low}`}>{riskLabel(risk)}</span>;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(value));
}
