import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  ClipboardCheck,
  Database,
  FileText,
  PlayCircle
} from "lucide-react";
import Link from "next/link";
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
  selectedDatasetId,
  jobs,
  selectedJob,
  caseResults,
  reports,
  selectedReport
}: {
  datasets: DatasetItem[];
  cases: DatasetCaseItem[];
  selectedDatasetId?: string;
  jobs: EvaluationJobItem[];
  selectedJob: EvaluationJobItem | null;
  caseResults: EvaluationCaseResultItem[];
  reports: ReportItem[];
  selectedReport: ReportItem | null;
}) {
  const totalCases = datasets.reduce((sum, dataset) => sum + dataset.case_count, 0);
  const completedJobs = jobs.filter((job) => job.status === "completed");
  const averageScore =
    completedJobs.length > 0
      ? Math.round(
          completedJobs.reduce((sum, job) => sum + Number(job.average_score ?? 0), 0) / completedJobs.length
        )
      : null;
  const selectedDataset = datasets.find((dataset) => dataset.id === selectedDatasetId) ?? datasets[0] ?? null;
  const selectedJobId = selectedJob?.id;
  const selectedReportId = selectedReport?.id;

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">评测中心</h1>
          <p className="mt-2 text-sm text-muted">
            用数据集沉淀测试样本，用评测任务运行这些样本，并用报告记录复盘结论。
          </p>
        </div>
        <div
          className="explainable-card rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft"
          data-hint="这页展示从样本沉淀、任务执行、样本级裁判到报告复盘的完整评测闭环。"
        >
          <p className="text-xs text-muted">当前页面状态</p>
          <p className="mt-1 text-sm font-semibold">运行与数据集评测闭环</p>
        </div>
      </header>

      <div className="grid grid-cols-4 gap-3">
        <Metric label="数据集" value={String(datasets.length)} icon={<Database className="h-4 w-4" />} description="数据集是一组评测样本的集合，例如知识库问答样本集或业务流程审批样本集。" />
        <Metric label="样本数" value={String(totalCases)} icon={<FileText className="h-4 w-4" />} description="样本是一次可复测的问题或任务，包含输入、期望行为、标签和来源。" />
        <Metric label="评测任务" value={String(jobs.length)} icon={<PlayCircle className="h-4 w-4" />} description="评测任务会拿一个数据集去测试指定 Agent 和版本，并生成每个样本的裁判结果。" />
        <Metric label="平均分" value={averageScore === null ? "未评估" : String(averageScore)} icon={<BarChart3 className="h-4 w-4" />} description="已完成评测任务的平均得分；没有已完成任务时显示未评估。" />
      </div>

      <section
        className="explainable-card rounded-lg border border-blue-100 bg-blue-50 p-4 shadow-soft"
        data-hint="评测对象关系说明用于解释数据集、样本、评测任务和报告之间的上下游关系。"
      >
        <div className="flex items-center gap-2">
          <ClipboardCheck className="h-4 w-4 text-accent" />
          <h2 className="text-sm font-semibold">评测对象关系</h2>
        </div>
        <div className="mt-3 grid gap-3 text-sm leading-6 text-muted lg:grid-cols-4">
          <Concept title="数据集" description="把同一类问题或流程样本放在一起，决定评测覆盖范围。" />
          <Concept title="样本库" description="展示选中数据集里的具体样本，每条样本都可追溯来源。" />
          <Concept title="评测任务" description="指定数据集、Agent 和版本后由 Worker 执行评测。" />
          <Concept title="报告" description="保存评测或诊断后的复盘结论，目前通过 API 或后台流程生成。" />
        </div>
      </section>

      <div className="grid grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)] gap-5">
        <section className="space-y-4">
          <PanelTitle icon={<Database className="h-4 w-4" />} title="数据集" />
          <p className="text-xs leading-5 text-muted">点击数据集卡片，会切换下方样本库展示的样本。</p>
          <div className="max-h-[360px] space-y-3 overflow-y-auto pr-1">
            {datasets.map((dataset) => (
              <Link
                key={dataset.id}
                data-role="dataset-select-link"
                href={evaluationHref({ datasetId: dataset.id, jobId: selectedJobId, reportId: selectedReportId })}
                className={
                  dataset.id === selectedDataset?.id
                    ? "explainable-card block rounded-lg border border-accent bg-blue-50 p-4 shadow-soft transition hover:-translate-y-0.5"
                    : "explainable-card block rounded-lg border border-line bg-white p-4 shadow-soft transition hover:-translate-y-0.5 hover:border-accent/60"
                }
                data-hint="点击后切换当前数据集，并在下方样本库查看该数据集中的测试样本。"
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
              </Link>
            ))}
          </div>

          <PanelTitle icon={<FileText className="h-4 w-4" />} title="样本库" />
          <section
            className="explainable-card rounded-lg border border-line bg-white shadow-soft"
            data-hint="样本库展示当前选中数据集里的测试样本。来自运行的样本可跳回原 Run；手动样本会显示维护来源。"
          >
            <div className="border-b border-line p-4">
              <h2 className="text-sm font-semibold">{selectedDataset?.name ?? "暂无选中数据集"}</h2>
              <p className="mt-1 text-xs leading-5 text-muted">
                样本库里的卡片代表一条可复测样本：输入问题或流程任务、期望行为、标签，以及它是手动创建还是从真实运行沉淀而来。
              </p>
              <div className="mt-3 grid gap-2 text-xs md:grid-cols-2">
                <InfoBlock title="手动创建入口" text="当前页面先展示样本，不直接提供表单；可通过 POST /api/v1/datasets/{dataset_id}/cases 维护手动样本。" />
                <InfoBlock title="自动创建入口" text="高风险 Run 的诊断助手建议动作“确认加入回归测试集”，或 POST /api/v1/datasets/{dataset_id}/cases:from-run 会自动创建样本。" />
              </div>
            </div>
            <div className="max-h-[420px] overflow-y-auto">
              {cases.slice(0, 6).map((item) => (
                <article key={item.id} className="border-b border-line p-4 last:border-b-0">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium">{readableText(caseTitle(item))}</p>
                      <p className="mt-1 line-clamp-2 text-xs text-muted">{readableText(item.expected_behavior)}</p>
                    </div>
                    {item.source_run_id ? <Badge>来自运行</Badge> : <Badge>手动创建</Badge>}
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {item.tags.slice(0, 4).map((tag) => (
                      <span key={tag} className="rounded border border-line px-2 py-1 text-xs text-muted">
                        {readableText(tag)}
                      </span>
                    ))}
                  </div>
                  <div className="mt-3 text-xs">
                    {item.source_run_id ? (
                      <Link
                        data-role="case-source-link"
                        href={`/runs?run_id=${encodeURIComponent(item.source_run_id)}`}
                        className="inline-flex items-center gap-1 font-medium text-accent hover:underline"
                      >
                        查看来源 Run
                        <ArrowRight className="h-3 w-3" />
                      </Link>
                    ) : (
                      <span data-role="case-source-link" className="text-muted">
                        手动创建样本：没有来源 Run，可在样本维护 API 中更新。
                      </span>
                    )}
                  </div>
                </article>
              ))}
              {cases.length === 0 ? <EmptyState title="当前数据集暂无样本" description="可以从高风险运行加入回归测试集，或通过样本 API 手动创建。" /> : null}
            </div>
          </section>
        </section>

        <section className="space-y-4">
          <PanelTitle icon={<ClipboardCheck className="h-4 w-4" />} title="评测任务" />
          <p className="text-xs leading-5 text-muted">点击评测任务，会切换下方“样本级结果”。任务创建后由 Worker 执行。</p>
          <div
            className="explainable-card max-h-[420px] overflow-y-auto rounded-lg border border-line bg-white shadow-soft"
            data-hint="评测任务记录一次评测执行。它会把数据集中的每条样本交给指定 Agent 版本运行，再保存样本级结果。"
          >
            {jobs.slice(0, 6).map((job) => (
              <Link
                key={job.id}
                data-role="job-select-link"
                href={evaluationHref({ datasetId: selectedDataset?.id, jobId: job.id, reportId: selectedReportId })}
                className={
                  job.id === selectedJob?.id
                    ? "block border-b border-line bg-blue-50/70 p-4 last:border-b-0"
                    : "block border-b border-line p-4 transition last:border-b-0 hover:bg-slate-50"
                }
              >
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
              </Link>
            ))}
            {jobs.length === 0 ? (
              <EmptyState
                title="暂无评测任务"
                description="当前范围还没有创建评测任务。任务用于让 Worker 按数据集批量测试某个 Agent 版本；创建入口是 POST /api/v1/evaluation-jobs，创建后 Worker 会自动执行。"
              />
            ) : null}
          </div>

          <PanelTitle icon={<AlertTriangle className="h-4 w-4" />} title="样本级结果" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="样本级结果是一条评测任务中每个样本的裁判结果。它说明该样本是否通过、得分多少、风险等级是什么。"
          >
            {selectedJob ? (
              <div className="mb-4 flex items-center justify-between gap-3">
                <div>
                  <h2 className="text-sm font-semibold">{selectedJob.name}</h2>
                  <p className="mt-1 text-xs leading-5 text-muted">
                    当前展示 {caseResults.length} 条样本级结果；如果这里为空，表示该任务尚未完成样本裁判，或该任务创建时没有可执行样本。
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
                      <p className="text-sm font-medium">{readableText(caseTitle(result.dataset_case))}</p>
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
              {caseResults.length === 0 ? (
                <EmptyState
                  title="当前任务没有样本结果"
                  description="样本级结果由 Worker 在评测任务执行后写入；通常不需要手动添加。需要结果时，请先确认任务关联的数据集有样本，并通过 POST /api/v1/evaluation-jobs 创建或重新触发任务。"
                />
              ) : null}
            </div>
          </div>

          <PanelTitle icon={<FileText className="h-4 w-4" />} title="报告" />
          <section
            className="explainable-card rounded-lg border border-line bg-white shadow-soft"
            data-hint="报告用于保存一次评测或诊断后的总结。点击报告条目可在下方查看报告摘要和关联对象。"
          >
            <div className="border-b border-line p-4 text-xs leading-5 text-muted">
              报告目前通过 <span className="font-medium text-ink">POST /api/v1/reports</span>、演示种子数据或后续诊断流程生成；本页先提供查看和复盘入口。
            </div>
            {reports.slice(0, 4).map((report) => (
              <Link
                key={report.id}
                data-role="report-select-link"
                href={evaluationHref({ datasetId: selectedDataset?.id, jobId: selectedJobId, reportId: report.id })}
                className={
                  report.id === selectedReport?.id
                    ? "block border-b border-line bg-blue-50/70 p-4 last:border-b-0"
                    : "block border-b border-line p-4 transition last:border-b-0 hover:bg-slate-50"
                }
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{readableText(report.title)}</h2>
                    <p className="mt-1 text-xs text-muted">
                      {reportTypeLabel(report.report_type)} / {report.agent?.name ?? "全局"} / {formatDate(report.created_at)}
                    </p>
                  </div>
                  <Badge>{sourceLabel(report.created_by)}</Badge>
                </div>
                <p className="mt-3 line-clamp-2 text-xs leading-5 text-muted">{readableText(report.content_markdown.replace(/^#\s*/, ""))}</p>
              </Link>
            ))}
            {selectedReport ? (
              <article className="border-t border-line bg-slate-50 p-4">
                <p className="text-xs font-medium text-muted">当前选中报告</p>
                <h3 className="mt-1 text-sm font-semibold">{readableText(selectedReport.title)}</h3>
                <p className="mt-2 whitespace-pre-wrap text-xs leading-5 text-muted">
                  {readableText(selectedReport.content_markdown.replace(/^#\s*/, ""))}
                </p>
              </article>
            ) : null}
          </section>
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

function Concept({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-md border border-blue-100 bg-white/70 p-3">
      <p className="font-semibold text-ink">{title}</p>
      <p className="mt-1 text-xs leading-5">{description}</p>
    </div>
  );
}

function InfoBlock({ title, text }: { title: string; text: string }) {
  return (
    <div className="rounded-md border border-line bg-slate-50 p-3">
      <p className="font-semibold text-ink">{title}</p>
      <p className="mt-1 leading-5 text-muted">{text}</p>
    </div>
  );
}

function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="m-4 rounded-md border border-line bg-slate-50 p-4">
      <p className="text-sm font-semibold">{title}</p>
      <p className="mt-2 text-sm leading-6 text-muted">{description}</p>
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

function evaluationHref({
  datasetId,
  jobId,
  reportId
}: {
  datasetId?: string | null;
  jobId?: string | null;
  reportId?: string | null;
}) {
  const params = new URLSearchParams();
  if (datasetId) {
    params.set("dataset_id", datasetId);
  }
  if (jobId) {
    params.set("job_id", jobId);
  }
  if (reportId) {
    params.set("report_id", reportId);
  }
  const query = params.toString();
  return query ? `/evaluations?${query}` : "/evaluations";
}

function caseTitle(item: DatasetCaseItem) {
  return String(item.input_payload.question ?? item.input_payload.task ?? item.input_payload.input ?? item.id);
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(value));
}
