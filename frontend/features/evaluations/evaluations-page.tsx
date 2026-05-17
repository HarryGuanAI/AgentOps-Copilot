"use client";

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
import { useRouter } from "next/navigation";
import type { FormEvent, ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";

import type { AgentItem } from "@/lib/types/agents";
import {
  createDataset as createDatasetRequest,
  createDatasetCase,
  createDatasetCaseFromRun,
  createEvaluationJob
} from "@/lib/api/evaluations";
import { createReport } from "@/lib/api/reports";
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
  selectedReport,
  agents
}: {
  datasets: DatasetItem[];
  cases: DatasetCaseItem[];
  selectedDatasetId?: string;
  jobs: EvaluationJobItem[];
  selectedJob: EvaluationJobItem | null;
  caseResults: EvaluationCaseResultItem[];
  reports: ReportItem[];
  selectedReport: ReportItem | null;
  agents: AgentItem[];
}) {
  const router = useRouter();
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [formMessage, setFormMessage] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [selectedAgentId, setSelectedAgentId] = useState("");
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
  const compatibleAgents = useMemo(
    () => agents.filter((agent) => !selectedDataset || agent.agent_type === selectedDataset.agent_type),
    [agents, selectedDataset]
  );
  const selectedJobAgent = compatibleAgents.find((agent) => agent.id === selectedAgentId) ?? compatibleAgents[0] ?? null;

  useEffect(() => {
    if (compatibleAgents.length === 0) {
      setSelectedAgentId("");
      return;
    }
    if (!compatibleAgents.some((agent) => agent.id === selectedAgentId)) {
      setSelectedAgentId(compatibleAgents[0].id);
    }
  }, [compatibleAgents, selectedAgentId]);

  async function runAction(action: string, task: () => Promise<void>) {
    setBusyAction(action);
    setFormError(null);
    setFormMessage(null);
    try {
      await task();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "操作失败，请稍后重试。");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleCreateDataset(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await runAction("dataset", async () => {
      const dataset = await createDatasetRequest({
        name: String(form.get("name") ?? "").trim(),
        agent_type: String(form.get("agent_type") ?? "rag") as "rag" | "workflow",
        description: String(form.get("description") ?? "").trim(),
        metadata: { source: "manual" }
      });
      setFormMessage("数据集已创建。");
      router.push(evaluationHref({ datasetId: dataset.id, reportId: selectedReportId }));
      router.refresh();
    });
  }

  async function handleCreateCase(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedDataset) {
      setFormError("请先选择一个数据集。");
      return;
    }
    const form = new FormData(event.currentTarget);
    const userInput = String(form.get("input") ?? "").trim();
    await runAction("case", async () => {
      await createDatasetCase(selectedDataset.id, {
        input_payload: selectedDataset.agent_type === "workflow" ? { task: userInput } : { question: userInput },
        expected_behavior: String(form.get("expected_behavior") ?? "").trim(),
        evaluation_criteria: defaultCriteria(selectedDataset.agent_type),
        tags: splitTags(String(form.get("tags") ?? "")),
        metadata: { source: "manual" }
      });
      setFormMessage("样本已手动创建。");
      router.refresh();
    });
  }

  async function handleCreateCaseFromRun(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedDataset) {
      setFormError("请先选择一个数据集。");
      return;
    }
    const form = new FormData(event.currentTarget);
    await runAction("case-from-run", async () => {
      await createDatasetCaseFromRun(selectedDataset.id, {
        run_id: String(form.get("run_id") ?? "").trim(),
        expected_behavior: String(form.get("expected_behavior") ?? "").trim() || undefined,
        tags: splitTags(String(form.get("tags") ?? "")),
        metadata: { source: "from_run" }
      });
      setFormMessage("已从 Run 自动创建样本。");
      router.refresh();
    });
  }

  async function handleCreateJob(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedDataset) {
      setFormError("请先选择一个数据集。");
      return;
    }
    const form = new FormData(event.currentTarget);
    const agent = selectedJobAgent;
    if (!agent) {
      setFormError("请先选择一个和当前数据集类型匹配的 Agent。");
      return;
    }
    await runAction("job", async () => {
      const job = await createEvaluationJob({
        name: String(form.get("name") ?? "").trim(),
        dataset_id: selectedDataset.id,
        agent_id: agent.id,
        agent_version_id: agent?.current_version?.id ?? null,
        trigger_type: "manual"
      });
      setFormMessage("评测任务已创建，Worker 会自动执行。");
      router.push(evaluationHref({ datasetId: selectedDataset.id, jobId: job.id, reportId: selectedReportId }));
      router.refresh();
    });
  }

  async function handleCreateReport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedJob) {
      setFormError("请先选择一个已创建的评测任务，再生成报告。");
      return;
    }
    const form = new FormData(event.currentTarget);
    await runAction("report", async () => {
      const title = String(form.get("title") ?? "").trim() || `评测报告：${selectedJob.name}`;
      const content = buildEvaluationReportMarkdown({
        dataset: selectedDataset,
        job: selectedJob,
        caseResults,
        notes: String(form.get("notes") ?? "").trim()
      });
      const report = await createReport({
        report_type: String(form.get("report_type") ?? "evaluation"),
        title,
        scope: { page: "evaluations", dataset_id: selectedDataset?.id, job_id: selectedJobId },
        content_markdown: content,
        evaluation_job_id: selectedJobId ?? null,
        created_by: "api"
      });
      setFormMessage("报告已生成。");
      router.push(evaluationHref({ datasetId: selectedDataset?.id, jobId: selectedJobId, reportId: report.id }));
      router.refresh();
    });
  }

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

      <FormNotice message={formMessage} error={formError} />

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

      <section className="grid gap-4 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <form
          data-role="dataset-create-form"
          onSubmit={handleCreateDataset}
          className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
          data-hint="创建数据集后，可以在该数据集下继续添加手动样本或从真实 Run 自动沉淀样本。"
        >
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-accent" />
            <h2 className="text-sm font-semibold">添加数据集</h2>
          </div>
          <div className="mt-3 grid gap-2">
            <input name="name" required placeholder="数据集名称，例如：采购审批回归集" className="h-10 rounded-md border border-line px-3 text-sm outline-none focus:border-accent" />
            <select name="agent_type" defaultValue="rag" className="h-10 rounded-md border border-line px-3 text-sm outline-none focus:border-accent">
              <option value="rag">知识库问答</option>
              <option value="workflow">业务流程</option>
            </select>
            <textarea name="description" placeholder="说明这个数据集覆盖什么问题或流程" className="min-h-20 rounded-md border border-line px-3 py-2 text-sm outline-none focus:border-accent" />
          </div>
          <button type="submit" disabled={busyAction === "dataset"} className="mt-3 h-10 rounded-md bg-ink px-4 text-sm font-semibold text-white disabled:opacity-60">
            {busyAction === "dataset" ? "创建中..." : "创建数据集"}
          </button>
        </form>

        <form
          data-role="job-create-form"
          onSubmit={handleCreateJob}
          className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
          data-hint="创建评测任务后，后端会把任务投递给 Worker，由 Worker 自动运行样本并写回样本级结果。"
        >
          <div className="flex items-center gap-2">
            <PlayCircle className="h-4 w-4 text-accent" />
            <h2 className="text-sm font-semibold">创建评测任务</h2>
          </div>
          <p className="mt-2 text-xs leading-5 text-muted">
            基于当前选中的数据集创建。任务创建后 Worker 会自动执行，不需要手动启动。
          </p>
          <div className="mt-3 grid gap-2 text-xs md:grid-cols-2">
            <div
              data-role="job-dataset-summary"
              className="rounded-md border border-blue-100 bg-blue-50 p-3 leading-5 text-muted"
            >
              <p className="font-semibold text-ink">本次使用的数据集</p>
              <p className="mt-1">
                {selectedDataset
                  ? `${selectedDataset.name}，类型为${agentTypeLabel(selectedDataset.agent_type)}，当前包含 ${selectedDataset.case_count} 条样本。`
                  : "请先在左侧创建或选择一个数据集。"}
              </p>
            </div>
            <div
              data-role="job-agent-summary"
              className="rounded-md border border-blue-100 bg-blue-50 p-3 leading-5 text-muted"
            >
              <p className="font-semibold text-ink">本次执行的 Agent</p>
              <p className="mt-1">
                {selectedJobAgent
                  ? `${selectedJobAgent.name}，${agentTypeLabel(selectedJobAgent.agent_type)}，环境 ${selectedJobAgent.environment}，版本 ${selectedJobAgent.current_version?.version ?? "未上报"}。`
                  : "当前数据集类型下没有可用 Agent。"}
              </p>
            </div>
          </div>
          <div className="mt-3 grid gap-2 md:grid-cols-[minmax(0,1fr)_220px]">
            <input name="name" required placeholder="任务名称，例如：RAG v2 回归评测" className="h-10 rounded-md border border-line px-3 text-sm outline-none focus:border-accent" />
            <select
              name="agent_id"
              required
              value={selectedJobAgent?.id ?? ""}
              onChange={(event) => setSelectedAgentId(event.target.value)}
              className="h-10 rounded-md border border-line px-3 text-sm outline-none focus:border-accent"
            >
              <option value="">选择 Agent</option>
              {compatibleAgents.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {agent.name} / {agentTypeLabel(agent.agent_type)} / {agent.environment} / {agent.current_version?.version ?? "未上报版本"}
                </option>
              ))}
            </select>
          </div>
          <button type="submit" disabled={busyAction === "job" || !selectedDataset} className="mt-3 h-10 rounded-md bg-ink px-4 text-sm font-semibold text-white disabled:opacity-60">
            {busyAction === "job" ? "创建中..." : "创建并交给 Worker 执行"}
          </button>
        </form>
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
                <InfoBlock title="手动创建入口" text="填写下方表单会调用 POST /api/v1/datasets/{dataset_id}/cases，在当前数据集里创建人工维护样本。" />
                <InfoBlock title="自动创建入口" text="填写 Run ID 会调用 POST /api/v1/datasets/{dataset_id}/cases:from-run；也可以在高风险 Run 的诊断助手中确认加入回归测试集。" />
              </div>
              <div className="mt-4 grid gap-3 md:grid-cols-2">
                <form data-role="case-create-form" onSubmit={handleCreateCase} className="rounded-md border border-line bg-white p-3">
                  <p className="text-sm font-semibold">手动添加样本</p>
                  <div className="mt-2 grid gap-2">
                    <input name="input" required placeholder={selectedDataset?.agent_type === "workflow" ? "流程任务输入" : "问题输入"} className="h-9 rounded-md border border-line px-3 text-sm outline-none focus:border-accent" />
                    <textarea name="expected_behavior" required placeholder="期望行为，例如：证据不足时必须拒答" className="min-h-20 rounded-md border border-line px-3 py-2 text-sm outline-none focus:border-accent" />
                    <input name="tags" placeholder="标签，用逗号分隔" className="h-9 rounded-md border border-line px-3 text-sm outline-none focus:border-accent" />
                  </div>
                  <button type="submit" disabled={busyAction === "case" || !selectedDataset} className="mt-2 h-9 rounded-md bg-ink px-3 text-sm font-semibold text-white disabled:opacity-60">
                    {busyAction === "case" ? "添加中..." : "添加手动样本"}
                  </button>
                </form>

                <form data-role="case-from-run-form" onSubmit={handleCreateCaseFromRun} className="rounded-md border border-line bg-white p-3">
                  <p className="text-sm font-semibold">从 Run 自动添加</p>
                  <div className="mt-2 grid gap-2">
                    <input name="run_id" required placeholder="Run ID，例如 ingest_run_xxx" className="h-9 rounded-md border border-line px-3 text-sm outline-none focus:border-accent" />
                    <textarea name="expected_behavior" placeholder="期望行为，可留空由系统按 Run 生成" className="min-h-20 rounded-md border border-line px-3 py-2 text-sm outline-none focus:border-accent" />
                    <input name="tags" placeholder="标签，用逗号分隔" className="h-9 rounded-md border border-line px-3 text-sm outline-none focus:border-accent" />
                  </div>
                  <button type="submit" disabled={busyAction === "case-from-run" || !selectedDataset} className="mt-2 h-9 rounded-md bg-ink px-3 text-sm font-semibold text-white disabled:opacity-60">
                    {busyAction === "case-from-run" ? "添加中..." : "从 Run 添加样本"}
                  </button>
                </form>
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
              评测任务完成后，Worker 会自动生成报告并保存到数据库；这里也可以按当前选中的评测任务重新生成一份报告摘要。
            </div>
            <form data-role="report-create-form" onSubmit={handleCreateReport} className="border-b border-line p-4">
              <p className="text-sm font-semibold">生成当前评测报告</p>
              <p className="mt-1 text-xs leading-5 text-muted">
                不需要手写报告正文。系统会根据当前评测任务、样本级结果、通过率、平均分和失败样本自动组织 Markdown 内容。
              </p>
              <div className="mt-3 grid gap-2">
                <input name="title" placeholder={selectedJob ? `评测报告：${selectedJob.name}` : "报告标题，未填写时自动生成"} className="h-9 rounded-md border border-line px-3 text-sm outline-none focus:border-accent" />
                <select name="report_type" defaultValue="evaluation" className="h-9 rounded-md border border-line px-3 text-sm outline-none focus:border-accent">
                  <option value="evaluation">评测报告</option>
                  <option value="diagnosis">诊断报告</option>
                  <option value="comparison">对比报告</option>
                  <option value="weekly">周报</option>
                </select>
                <textarea name="notes" placeholder="补充说明（可选），例如本次评测的背景或发布判断" className="min-h-20 rounded-md border border-line px-3 py-2 text-sm outline-none focus:border-accent" />
              </div>
              <button type="submit" disabled={busyAction === "report" || !selectedJob} className="mt-2 h-9 rounded-md bg-ink px-3 text-sm font-semibold text-white disabled:opacity-60">
                {busyAction === "report" ? "生成中..." : "生成当前评测报告"}
              </button>
            </form>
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
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-medium text-muted">当前选中报告</p>
                    <h3 className="mt-1 text-sm font-semibold">{readableText(selectedReport.title)}</h3>
                  </div>
                  <a
                    data-role="report-download-link"
                    href={reportDownloadHref(selectedReport)}
                    download={`${safeFilename(selectedReport.title)}.md`}
                    className="rounded-md border border-line bg-white px-3 py-2 text-xs font-semibold text-ink hover:border-accent"
                  >
                    下载 Markdown
                  </a>
                </div>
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

function FormNotice({ message, error }: { message: string | null; error: string | null }) {
  if (!message && !error) {
    return null;
  }

  return (
    <div
      className={
        error
          ? "rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-danger"
          : "rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800"
      }
    >
      {error ?? message}
    </div>
  );
}

function defaultCriteria(agentType: "rag" | "workflow") {
  return agentType === "workflow"
    ? ["approval_checkpoint", "rule_compliance", "tool_correctness"]
    : ["groundedness", "citation_coverage", "hallucination_risk"];
}

function splitTags(value: string) {
  return value
    .split(/[，,]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function buildEvaluationReportMarkdown({
  dataset,
  job,
  caseResults,
  notes
}: {
  dataset: DatasetItem | null;
  job: EvaluationJobItem;
  caseResults: EvaluationCaseResultItem[];
  notes: string;
}) {
  const lines = [
    `# 评测报告：${job.name}`,
    "",
    "## 任务概览",
    `- 数据集：${dataset?.name ?? job.dataset.name ?? job.dataset_id}`,
    `- Agent：${job.agent.name ?? job.agent_id}`,
    `- Agent 版本：${job.agent_version?.version ?? "未指定版本"}`,
    `- 任务状态：${statusLabel(job.status)}`,
    `- 样本结果数：${caseResults.length}`,
    `- 通过率：${job.pass_rate ? `${job.pass_rate}%` : "未生成"}`,
    `- 平均分：${job.average_score ?? "未评估"}`,
    `- 失败样本：${job.failed_case_count}`,
    "",
    "## 样本结果摘要",
    "| 样本 | 状态 | 分数 | 风险 | 裁判摘要 |",
    "| --- | --- | ---: | --- | --- |",
    ...caseResults.slice(0, 20).map((result) => {
      const summary = String(result.judge_output.summary ?? "暂无裁判摘要");
      return `| ${markdownCell(caseTitle(result.dataset_case))} | ${statusLabel(result.status)} | ${result.score} | ${riskLabel(result.risk_level)} | ${markdownCell(summary)} |`;
    })
  ];
  if (caseResults.length === 0) {
    lines.push("| 暂无样本结果 | - | - | - | 当前任务还没有样本级结果，请确认 Worker 已完成执行。 |");
  }
  if (caseResults.length > 20) {
    lines.push("| 其余样本 | 已省略 | - | - | 本报告仅展示前 20 条，完整结果请查看评测任务详情。 |");
  }
  lines.push("", "## 结论", evaluationReportConclusion(job, caseResults));
  if (notes) {
    lines.push("", "## 补充说明", notes);
  }
  return lines.join("\n");
}

function evaluationReportConclusion(job: EvaluationJobItem, caseResults: EvaluationCaseResultItem[]) {
  if (caseResults.length === 0) {
    return "当前评测任务还没有样本级结果，建议等待 Worker 完成或重新触发评测任务。";
  }
  if (job.failed_case_count > 0) {
    return "本次评测存在失败样本，建议优先查看失败样本和高风险样本，并将修复后的行为纳入后续回归评测。";
  }
  return "本次评测样本全部通过，可作为后续版本回归评测的参考基线。";
}

function markdownCell(value: string) {
  return value.replace(/\|/g, "\\|").replace(/\r?\n/g, " ").slice(0, 180);
}

function reportDownloadHref(report: ReportItem) {
  return `data:text/markdown;charset=utf-8,${encodeURIComponent(report.content_markdown)}`;
}

function safeFilename(value: string) {
  return value.replace(/[\\/:*?"<>|]/g, "_").slice(0, 80) || "agentops-report";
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
