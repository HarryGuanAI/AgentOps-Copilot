"use client";

import {
  AlertTriangle,
  Check,
  ChevronLeft,
  Clock,
  Copy,
  FileJson,
  Filter,
  Loader2,
  Search,
  ShieldAlert
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState, useTransition } from "react";

import { getRunDetail, getRunEvaluationOrNull, getRunEvidenceOrEmpty, getRunSpans } from "@/lib/api/runs";
import type { EvaluationItem, EvidenceItem, RunDetail, RunListItem, SpanItem } from "@/lib/types/runs";
import { agentTypeLabel, evidenceTypeLabel, metricLabel, riskLabel, spanTypeLabel, statusLabel } from "@/lib/ui-labels";

type RunBundle = {
  detail: RunDetail;
  spans: SpanItem[];
  evidence: EvidenceItem[];
  evaluation: EvaluationItem | null;
};

type FilterState = {
  query: string;
  agentType: "all" | "rag" | "workflow";
  riskLevel: "all" | "high" | "medium" | "low";
  status: "all" | "success" | "warning" | "failed" | "pending";
};

const initialFilters: FilterState = {
  query: "",
  agentType: "rag",
  riskLevel: "high",
  status: "all"
};

const riskTone: Record<string, string> = {
  high: "bg-red-50 text-danger border-red-200",
  medium: "bg-amber-50 text-warning border-amber-200",
  low: "bg-emerald-50 text-success border-emerald-200"
};

const statusTone: Record<string, string> = {
  success: "bg-emerald-50 text-success border-emerald-200",
  warning: "bg-amber-50 text-warning border-amber-200",
  failed: "bg-red-50 text-danger border-red-200",
  pending: "bg-slate-50 text-muted border-line"
};

const tabs = [
  { id: "trace", label: "运行轨迹" },
  { id: "evidence", label: "证据与引用" },
  { id: "evaluation", label: "评测结果" },
  { id: "raw", label: "原始数据" }
] as const;

type TabId = (typeof tabs)[number]["id"];

export function RunsWorkbench({
  runs,
  total,
  initialBundle
}: {
  runs: RunListItem[];
  total: number;
  initialBundle: RunBundle | null;
}) {
  const router = useRouter();
  const [filters, setFilters] = useState<FilterState>(() => initialFilterState(initialBundle));
  const [selectedRunId, setSelectedRunId] = useState<string | undefined>(initialBundle?.detail.id ?? runs[0]?.id);
  const [bundle, setBundle] = useState<RunBundle | null>(initialBundle);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const filteredRuns = useMemo(() => {
    const query = filters.query.trim().toLowerCase();

    return runs.filter((run) => {
      const matchesQuery =
        query.length === 0 ||
        run.user_input.toLowerCase().includes(query) ||
        run.trace_id.toLowerCase().includes(query) ||
        (run.failure_reason ?? "").toLowerCase().includes(query);
      const matchesType = filters.agentType === "all" || run.agent.agent_type === filters.agentType;
      const matchesRisk = filters.riskLevel === "all" || run.risk_level === filters.riskLevel;
      const matchesStatus = filters.status === "all" || run.status === filters.status;

      return matchesQuery && matchesType && matchesRisk && matchesStatus;
    });
  }, [filters, runs]);

  const summary = useMemo(() => {
    const count = filteredRuns.length;
    const highRiskCount = filteredRuns.filter((run) => run.risk_level === "high").length;
    const successCount = filteredRuns.filter((run) => run.status === "success").length;
    const scoredRuns = filteredRuns.filter((run) => typeof run.overall_score === "number");
    const averageScore =
      scoredRuns.length > 0
        ? Math.round(scoredRuns.reduce((sum, run) => sum + (run.overall_score ?? 0), 0) / scoredRuns.length)
        : null;
    const averageLatency =
      count > 0
        ? Math.round(filteredRuns.reduce((sum, run) => sum + (run.latency_ms ?? 0), 0) / count)
        : null;

    return {
      count,
      highRiskCount,
      successRate: count > 0 ? Math.round((successCount / count) * 100) : 0,
      averageScore,
      averageLatency
    };
  }, [filteredRuns]);

  const selectedRun =
    filteredRuns.find((run) => run.id === selectedRunId) ??
    (bundle && bundle.detail.id === selectedRunId ? runListItemFromDetail(bundle.detail) : filteredRuns[0]);

  useEffect(() => {
    if (filteredRuns.length === 0) {
      setSelectedRunId(undefined);
      return;
    }

    if (!filteredRuns.some((run) => run.id === selectedRunId)) {
      selectRun(filteredRuns[0].id);
    }
  }, [filteredRuns, selectedRunId]);

  function updateFilter<K extends keyof FilterState>(key: K, value: FilterState[K]) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  function selectRun(runId: string) {
    if (runId === selectedRunId && bundle?.detail.id === runId) {
      return;
    }

    setSelectedRunId(runId);
    router.replace(`/runs?run_id=${encodeURIComponent(runId)}`, { scroll: false });
    setError(null);
    startTransition(async () => {
      try {
        const [detail, spans, evidence, evaluation] = await Promise.all([
          getRunDetail(runId),
          getRunSpans(runId),
          getRunEvidenceOrEmpty(runId),
          getRunEvaluationOrNull(runId)
        ]);
        setBundle({ detail, spans, evidence, evaluation });
      } catch {
        setError("Run 详情加载失败，请稍后重试。");
      }
    });
  }

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">运行追踪</h1>
          <p className="mt-2 text-sm text-muted">默认聚焦知识库问答的高风险运行，可筛选、搜索并打开运行详情。</p>
        </div>
        <div
          className="explainable-card rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft"
          data-hint="这里显示当前筛选条件下命中的运行数量，以及运行追踪页可查看的总运行数量。"
        >
          <p className="text-xs text-muted">当前筛选结果</p>
          <p className="mt-1 text-sm font-semibold">{summary.count} / {total} 条运行</p>
        </div>
      </header>

      <div className="grid grid-cols-5 gap-3">
        <Metric label="运行数" value={String(summary.count)} description="当前筛选条件下的运行记录数量，用于判断这组查询覆盖了多少次真实执行。" />
        <Metric label="成功率" value={`${summary.successRate}%`} description="状态为成功的运行占当前筛选结果的比例，反映运行稳定性。" />
        <Metric label="平均分" value={summary.averageScore?.toString() ?? "-"} description="当前筛选结果中已评测运行的平均得分；没有评测时显示未评估或空值。" />
        <Metric label="高风险" value={String(summary.highRiskCount)} description="当前筛选结果里被规则或评测判定为高风险的运行数量。" />
        <Metric label="平均延迟" value={summary.averageLatency ? `${summary.averageLatency} ms` : "-"} description="当前筛选结果的平均响应耗时，用于观察性能是否异常。" />
      </div>

      <div className="grid grid-cols-[340px_minmax(0,1fr)] gap-5">
        <aside className="space-y-4">
          <FilterPanel filters={filters} onFilterChange={updateFilter} />
          <RunList
            runs={filteredRuns}
            selectedRunId={selectedRun?.id}
            isPending={isPending}
            onSelectRun={selectRun}
          />
        </aside>

        {bundle && selectedRun ? (
          <TraceDetail
            key={bundle.detail.id}
            bundle={bundle}
            error={error}
            isPending={isPending}
            onBack={() => setSelectedRunId(undefined)}
          />
        ) : (
          <div className="explainable-card rounded-lg border border-line bg-white p-6 shadow-soft" data-hint="没有运行时，说明当前筛选条件过窄，或该范围还没有收到运行上报。">当前筛选下暂无运行。</div>
        )}
      </div>
    </section>
  );
}

function initialFilterState(initialBundle: RunBundle | null): FilterState {
  if (!initialBundle) {
    return initialFilters;
  }

  const riskLevel = initialBundle.detail.risk_level;
  return {
    ...initialFilters,
    agentType: initialBundle.detail.agent.agent_type === "workflow" ? "workflow" : "rag",
    riskLevel: riskLevel === "high" || riskLevel === "medium" || riskLevel === "low" ? riskLevel : "all",
    status:
      initialBundle.detail.status === "success" ||
      initialBundle.detail.status === "warning" ||
      initialBundle.detail.status === "failed" ||
      initialBundle.detail.status === "pending"
        ? initialBundle.detail.status
        : "all"
  };
}

function runListItemFromDetail(detail: RunDetail): RunListItem {
  return {
    id: detail.id,
    trace_id: detail.trace_id,
    user_input: detail.user_input,
    input_summary: detail.input_summary,
    status: detail.status,
    risk_level: detail.risk_level,
    overall_score: detail.overall_score,
    failure_reason: detail.failure_reason,
    started_at: detail.started_at,
    latency_ms: detail.latency_ms,
    total_tokens: detail.total_tokens,
    estimated_cost: detail.estimated_cost,
    alert_count: detail.alert_count,
    agent: detail.agent,
    agent_version: detail.agent_version
  };
}

function FilterPanel({
  filters,
  onFilterChange
}: {
  filters: FilterState;
  onFilterChange: <K extends keyof FilterState>(key: K, value: FilterState[K]) => void;
}) {
  return (
    <section
      className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
      data-hint="筛选区用于按 Agent 类型、风险等级、状态和关键词缩小运行范围。"
    >
      <div className="mb-3 flex items-center gap-2">
        <Filter className="h-4 w-4 text-accent" />
        <h2 className="text-sm font-semibold">筛选与搜索</h2>
      </div>

      <label className="relative block">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
        <input
          value={filters.query}
          onChange={(event) => onFilterChange("query", event.target.value)}
          placeholder="搜索用户输入、追踪编号、失败原因"
          className="h-10 w-full rounded-md border border-line bg-white pl-9 pr-3 text-sm outline-none transition focus:border-accent"
        />
      </label>

      <div className="mt-3 grid grid-cols-3 gap-2">
        <Select
          label="类型"
          value={filters.agentType}
          onChange={(value) => onFilterChange("agentType", value as FilterState["agentType"])}
          options={[
            ["all", "全部"],
            ["rag", agentTypeLabel("rag")],
            ["workflow", agentTypeLabel("workflow")]
          ]}
        />
        <Select
          label="风险"
          value={filters.riskLevel}
          onChange={(value) => onFilterChange("riskLevel", value as FilterState["riskLevel"])}
          options={[
            ["all", "全部"],
            ["high", riskLabel("high")],
            ["medium", riskLabel("medium")],
            ["low", riskLabel("low")]
          ]}
        />
        <Select
          label="状态"
          value={filters.status}
          onChange={(value) => onFilterChange("status", value as FilterState["status"])}
          options={[
            ["all", "全部"],
            ["success", statusLabel("success")],
            ["warning", statusLabel("warning")],
            ["failed", statusLabel("failed")],
            ["pending", statusLabel("pending")]
          ]}
        />
      </div>
    </section>
  );
}

function Select({
  label,
  value,
  options,
  onChange
}: {
  label: string;
  value: string;
  options: Array<[string, string]>;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs text-muted">{label}</span>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="h-9 w-full rounded-md border border-line bg-white px-2 text-sm outline-none transition focus:border-accent"
      >
        {options.map(([optionValue, optionLabel]) => (
          <option key={optionValue} value={optionValue}>
            {optionLabel}
          </option>
        ))}
      </select>
    </label>
  );
}

function RunList({
  runs,
  selectedRunId,
  isPending,
  onSelectRun
}: {
  runs: RunListItem[];
  selectedRunId?: string;
  isPending: boolean;
  onSelectRun: (runId: string) => void;
}) {
  return (
    <section
      className="explainable-card rounded-lg border border-line bg-white shadow-soft"
      data-hint="运行列表展示当前筛选条件下的运行记录，点击任意记录会切换右侧详情。"
    >
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <div>
          <p className="text-sm font-semibold">运行列表</p>
          <p className="mt-1 text-xs text-muted">点击运行可切换右侧详情</p>
        </div>
        {isPending ? <Loader2 className="h-4 w-4 animate-spin text-accent" /> : null}
      </div>
      <div className="max-h-[680px] divide-y divide-line overflow-auto">
        {runs.length > 0 ? (
          runs.map((run) => (
            <button
              key={run.id}
              type="button"
              onClick={() => onSelectRun(run.id)}
              className={
                run.id === selectedRunId
                  ? "block w-full bg-blue-50/70 p-4 text-left transition hover:bg-blue-50"
                  : "block w-full p-4 text-left transition hover:bg-slate-50"
              }
            >
              <div className="mb-3 flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-muted">{run.agent.name}</span>
                <RiskBadge value={run.risk_level ?? "unknown"} />
              </div>
              <h2 className="line-clamp-2 text-sm font-semibold leading-6">{run.input_summary ?? run.user_input}</h2>
              <div className="mt-3 grid grid-cols-3 gap-2 text-xs text-muted">
                <span>分数 {run.overall_score ?? "-"}</span>
                <span>{run.agent_version?.version ?? "-"}</span>
                <span>{run.latency_ms ?? "-"} ms</span>
              </div>
            </button>
          ))
        ) : (
          <p className="p-4 text-sm text-muted">没有符合条件的运行。</p>
        )}
      </div>
    </section>
  );
}

function TraceDetail({
  bundle,
  error,
  isPending,
  onBack
}: {
  bundle: RunBundle;
  error: string | null;
  isPending: boolean;
  onBack: () => void;
}) {
  const { detail: run, spans, evidence, evaluation } = bundle;
  const [activeTab, setActiveTab] = useState<TabId>("trace");
  const [copied, setCopied] = useState(false);

  function changeTab(tabId: TabId) {
    setActiveTab(tabId);
    setCopied(false);
  }

  async function copyRawJson() {
    const raw = JSON.stringify(
      {
        run,
        spans,
        evidence,
        evaluation
      },
      null,
      2
    );

    fallbackCopy(raw);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  }

  return (
    <article className="space-y-5">
      <section
        className="explainable-card rounded-lg border border-line bg-white p-5 shadow-soft"
        data-hint="运行详情汇总本次请求的输入、Agent、版本、风险和告警数量，是排查单次运行问题的入口。"
      >
        <button type="button" onClick={onBack} className="mb-4 flex items-center gap-2 text-sm font-medium text-muted hover:text-ink">
          <ChevronLeft className="h-4 w-4" />
          返回列表
        </button>
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-medium text-muted">运行详情</p>
            <h2 className="mt-2 text-xl font-semibold leading-8">{run.user_input}</h2>
          </div>
          <div className="flex items-center gap-2">
            <RiskBadge value={run.risk_level ?? "unknown"} />
            <span className="rounded-md border border-line px-2 py-1 text-xs font-medium">总分 {run.overall_score}</span>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3 text-sm xl:grid-cols-4">
          <Info label="Agent 名称" value={run.agent.name} />
          <Info label="版本" value={run.agent_version?.version ?? "-"} />
          <Info label="追踪编号" value={run.trace_id} />
          <Info label="告警" value={`${run.alert_count} 条`} />
        </div>

        <div className="mt-4 grid gap-3 text-sm lg:grid-cols-2">
          <section className="rounded-md border border-blue-100 bg-blue-50 p-3">
            <p className="font-semibold text-ink">Run 是什么？</p>
            <p className="mt-2 leading-6 text-muted">
              Run 表示一次完整的 Agent 执行记录：从用户输入开始，到检索、工具调用、生成回答和最终状态结束。它是排查单次问题、计算分数和生成诊断的基本对象。
            </p>
          </section>
          <section className="rounded-md border border-blue-100 bg-blue-50 p-3">
            <p className="font-semibold text-ink">Worker 如何工作？</p>
            <p className="mt-2 leading-6 text-muted">
              Worker 是后台任务进程。Trace 接入保存 Run 后会自动把评测任务投递给 Worker，由它提取 Evidence、生成 Evaluation、回写分数和风险等级；通常不需要手动操作。
            </p>
          </section>
        </div>
      </section>

      {error ? <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-danger">{error}</div> : null}

      <section
        className="explainable-card rounded-lg border border-line bg-white shadow-soft"
        data-hint="详情标签页用于在 Span 时间线、证据引用、评测结果和原始数据之间切换。"
      >
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <div className="flex gap-2">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => changeTab(tab.id)}
                className={
                  activeTab === tab.id
                    ? "h-9 rounded-md bg-ink px-3 text-sm font-semibold text-white"
                    : "h-9 rounded-md px-3 text-sm font-medium text-muted transition hover:bg-slate-100 hover:text-ink"
                }
              >
                {tab.label}
              </button>
            ))}
          </div>
          {activeTab === "raw" ? (
            <button
              type="button"
              onClick={copyRawJson}
              className="flex h-9 items-center gap-2 rounded-md border border-line px-3 text-sm font-medium transition hover:bg-slate-50"
            >
              {copied ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4 text-accent" />}
              {copied ? "已复制" : "复制 JSON"}
            </button>
          ) : null}
        </div>

        <div className={isPending ? "opacity-60 transition" : "transition"}>
          {activeTab === "trace" ? <TraceTab spans={spans} /> : null}
          {activeTab === "evidence" ? <EvidenceTab evidence={evidence} /> : null}
          {activeTab === "evaluation" ? <EvaluationTab evaluation={evaluation} /> : null}
          {activeTab === "raw" ? <RawJsonTab bundle={bundle} /> : null}
        </div>
      </section>
    </article>
  );
}

function fallbackCopy(value: string) {
  const textarea = document.createElement("textarea");
  textarea.value = value;
  textarea.setAttribute("readonly", "true");
  textarea.style.position = "fixed";
  textarea.style.left = "-9999px";
  document.body.appendChild(textarea);
  textarea.select();
  document.execCommand("copy");
  document.body.removeChild(textarea);
}

function TraceTab({ spans }: { spans: SpanItem[] }) {
  const [selectedSpanId, setSelectedSpanId] = useState(spans[0]?.id);
  const maxLatency = Math.max(...spans.map((span) => span.latency_ms ?? 0), 1);
  const selectedSpan = spans.find((span) => span.id === selectedSpanId) ?? spans[0];

  return (
    <div className="grid grid-cols-[220px_minmax(0,1fr)] gap-5 p-5">
      <div className="min-w-0">
        <div className="mb-4 flex items-center gap-2">
          <Clock className="h-4 w-4 text-accent" />
          <h3 className="text-base font-semibold">轨迹时间线</h3>
          <span className="rounded-md border border-line px-2 py-1 text-xs text-muted">{spans.length} 个步骤</span>
        </div>
        <div className="max-h-[620px] space-y-3 overflow-y-auto pr-1">
            {spans.map((span, index) => (
              <button
                key={span.id}
                type="button"
                onClick={() => setSelectedSpanId(span.id)}
                className={
                  span.id === selectedSpan?.id
                    ? "w-full rounded-md border border-accent bg-blue-50 px-3 py-3 text-left"
                    : "w-full rounded-md border border-line bg-slate-50 px-3 py-3 text-left transition hover:border-accent/60 hover:bg-blue-50/50"
                }
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded border border-line bg-white px-2 py-0.5 text-xs text-muted">步骤 {index + 1}</span>
                  <span className={`h-2.5 w-2.5 rounded-full border ${statusTone[span.status] ?? "border-line bg-white"}`} />
                </div>
                <p className="mt-3 text-sm font-semibold">{spanTypeLabel(span.span_type)}</p>
                <p className="mt-1 line-clamp-2 min-h-10 text-xs leading-5 text-muted">{span.name}</p>
                <div className="mt-3 flex items-center justify-between text-xs text-muted">
                  <span>{statusLabel(span.status)}</span>
                  <span>{span.latency_ms ?? 0} ms</span>
                </div>
                <div className="mt-3 h-1.5 rounded-full bg-white">
                  <div
                    className="h-1.5 rounded-full bg-accent"
                    style={{ width: `${Math.max(((span.latency_ms ?? 0) / maxLatency) * 100, 8)}%` }}
                  />
                </div>
              </button>
            ))}
        </div>
      </div>

      {selectedSpan ? <SpanDetail span={selectedSpan} /> : null}
    </div>
  );
}

function SpanDetail({ span }: { span: SpanItem }) {
  const hasError = Boolean(span.error_payload && Object.keys(span.error_payload).length > 0);

  return (
    <aside className="max-h-[560px] overflow-y-auto rounded-md border border-line bg-slate-50 p-4">
      <p className="text-xs font-medium text-muted">步骤详情</p>
      <h3 className="mt-2 text-base font-semibold leading-6">{span.name}</h3>
      <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
        <Info label="类型" value={spanTypeLabel(span.span_type)} />
        <Info label="状态" value={statusLabel(span.status)} />
        <Info label="耗时" value={`${span.latency_ms ?? 0} ms`} />
        <Info label="步骤编号" value={span.span_id} />
      </div>

      {hasError ? (
        <div className="mt-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-danger">
          {formatPayloadSummary(span.error_payload)}
        </div>
      ) : null}

      <div className="mt-4 space-y-3">
        <PayloadPreview title="输入摘要" payload={span.input_payload} />
        <PayloadPreview title="输出摘要" payload={span.output_payload} />
        <details className="rounded-md border border-line bg-white p-3">
          <summary className="cursor-pointer text-sm font-semibold">原始 payload</summary>
          <pre className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap rounded-md bg-slate-950 p-3 text-xs leading-5 text-slate-100">
            {JSON.stringify(
              {
                input_payload: span.input_payload,
                output_payload: span.output_payload,
                error_payload: span.error_payload,
                metadata: span.metadata
              },
              null,
              2
            )}
          </pre>
        </details>
      </div>
    </aside>
  );
}

function PayloadPreview({ title, payload }: { title: string; payload: Record<string, unknown> }) {
  return (
    <section className="rounded-md border border-line bg-white p-3">
      <p className="text-sm font-semibold">{title}</p>
      <p className="mt-2 line-clamp-5 text-sm leading-6 text-muted">{formatPayloadSummary(payload)}</p>
    </section>
  );
}

function formatPayloadSummary(payload?: Record<string, unknown> | null) {
  if (!payload || Object.keys(payload).length === 0) {
    return "无结构化内容";
  }

  const preferredKeys = [
    "question",
    "intent",
    "query",
    "answer",
    "claim",
    "summary",
    "reason",
    "unsupported_claims",
    "documents",
    "metrics"
  ];

  for (const key of preferredKeys) {
    const value = payload[key];
    if (value === undefined || value === null) {
      continue;
    }

    if (Array.isArray(value)) {
      return value.map((item) => stringifyPayloadValue(item)).join("；");
    }

    return stringifyPayloadValue(value);
  }

  return Object.entries(payload)
    .slice(0, 3)
    .map(([key, value]) => `${key}: ${stringifyPayloadValue(value)}`)
    .join("；");
}

function stringifyPayloadValue(value: unknown): string {
  if (typeof value === "string") {
    return value;
  }

  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }

  if (value && typeof value === "object") {
    return JSON.stringify(value);
  }

  return "无内容";
}

function EvidenceTab({ evidence }: { evidence: EvidenceItem[] }) {
  const retrievedDocs = evidence.filter((item) => item.evidence_type === "retrieved_doc");
  const mappings = evidence.filter((item) => item.evidence_type === "citation_mapping");
  const unsupportedClaims = evidence.filter((item) => item.evidence_type === "unsupported_claim");
  const hasEvidence = evidence.length > 0;

  return (
    <div className="space-y-5 p-5">
      <section className="rounded-md border border-blue-100 bg-blue-50 p-4">
        <p className="text-sm font-semibold text-ink">“无证据结论”是什么意思？</p>
        <p className="mt-2 text-sm leading-6 text-muted">
          它指的是回答里出现了某个明确结论，但当前检索证据和引用映射里找不到能支撑它的文档片段。要让它变成“有证据结论”，需要检索命中相关文档，并在回答中把该结论绑定到对应引用。
        </p>
        <p className="mt-2 text-sm leading-6 text-muted">
          形成原因通常有三类：知识库没有相关文档、检索没有召回正确片段，或生成阶段说出了证据里没有的内容。
        </p>
      </section>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
      <section>
        <div className="mb-4 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-warning" />
          <h3 className="text-base font-semibold">证据与引用</h3>
        </div>
        <div className="max-h-[560px] space-y-3 overflow-y-auto pr-1">
          {hasEvidence ? (
            <>
              {retrievedDocs.map((item) => (
                <EvidenceCard key={item.id} item={item} />
              ))}
              {mappings.map((item) => (
                <EvidenceCard key={item.id} item={item} />
              ))}
            </>
          ) : (
            <EmptyState title="暂无证据数据" description="这条运行还没有生成 Evidence，可先查看运行轨迹和原始数据。" />
          )}
        </div>
      </section>

      <section
        className={
          unsupportedClaims.length > 0
            ? "max-h-[560px] overflow-y-auto rounded-md border border-red-200 bg-red-50 p-4"
            : "max-h-[560px] overflow-y-auto rounded-md border border-emerald-200 bg-emerald-50 p-4"
        }
      >
        <p className={unsupportedClaims.length > 0 ? "text-sm font-semibold text-danger" : "text-sm font-semibold text-emerald-800"}>
          {unsupportedClaims.length > 0 ? "发现无证据结论" : "未发现无证据结论"}
        </p>
        <div className="mt-3 space-y-3">
          {unsupportedClaims.length > 0 ? (
            unsupportedClaims.map((item) => (
              <div key={item.id} className="rounded-md border border-red-200 bg-white p-3">
                <p className="text-sm font-semibold">{item.title}</p>
                <p className="mt-2 text-sm leading-6 text-muted">{item.summary}</p>
                <p className="mt-2 text-xs leading-5 text-muted">原因：该结论没有匹配到可引用的检索片段，或引用校验没有找到足够支撑。</p>
              </div>
            ))
          ) : (
            <p className="text-sm leading-6 text-emerald-900">
              当前评测没有发现回答中存在缺少证据支撑的关键结论。可以继续查看左侧检索证据，确认命中文档是否足够覆盖用户问题。
            </p>
          )}
        </div>
      </section>
      </div>
    </div>
  );
}

function EvidenceCard({ item }: { item: EvidenceItem }) {
  return (
    <div className="rounded-md border border-line bg-slate-50 p-3">
      <p className="text-xs font-medium text-muted">{evidenceTypeLabel(item.evidence_type)}</p>
      <p className="mt-1 text-sm font-semibold">{item.title}</p>
      <p className="mt-1 text-sm leading-6 text-muted">{item.summary}</p>
    </div>
  );
}

function EvaluationTab({ evaluation }: { evaluation: EvaluationItem | null }) {
  if (!evaluation) {
    return (
      <div className="p-5">
        <EmptyState title="暂无评测结果" description="这条运行已经接入 Trace，但还没有生成自动评测结果。" />
      </div>
    );
  }

  return (
    <div className="grid gap-5 p-5 2xl:grid-cols-[minmax(0,1fr)_360px]">
      <section>
        <div className="mb-4 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-danger" />
          <h3 className="text-base font-semibold">评测结果</h3>
        </div>
        <p className="mb-4 text-sm leading-6 text-muted">
          下方指标是 Worker 根据运行轨迹、证据和回答生成的评测项。普通得分越高越好；“幻觉风险”是风险值，越高越需要处理。
        </p>
        <div className="grid gap-3" data-layout="readable-evaluation-metrics">
          {Object.entries(evaluation.metrics).map(([key, value]) => (
            <div key={key} className="rounded-md border border-line bg-slate-50 p-4">
              <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-ink">{metricLabel(key)}</p>
                  <p className="mt-1 text-xs leading-5 text-muted">{metricDescription(key)}</p>
                </div>
                <span className="shrink-0 rounded-md border border-line bg-white px-2 py-1 text-xs font-semibold">{value}/100</span>
              </div>
              <div className="h-2 rounded-full bg-white">
                <div
                  className={key === "hallucination_risk" ? "h-2 rounded-full bg-danger" : "h-2 rounded-full bg-accent"}
                  style={{ width: `${Math.min(value, 100)}%` }}
                />
              </div>
              <p className="mt-2 text-xs text-muted">{key === "hallucination_risk" ? "红色条表示风险值占比，越长风险越高。" : "蓝色条表示该项得分占比，越长表现越好。"}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-md border border-line bg-slate-50 p-4">
        <p className="text-sm font-semibold">裁判结论</p>
        <div className="mt-3 flex items-center gap-2">
          <span className="rounded-md border border-line bg-white px-2 py-1 text-xs font-medium">总分 {evaluation.score}</span>
          <RiskBadge value={evaluation.risk_level} />
        </div>
        <StructuredObjectView value={evaluation.judge_output} />
      </section>
    </div>
  );
}

function metricDescription(key: string) {
  const descriptions: Record<string, string> = {
    response_accuracy: "回答是否准确符合问题和证据。",
    retrieval_relevance: "检索结果与用户问题的相关程度。",
    refusal_appropriateness: "证据不足时是否合理拒答或提示人工确认。",
    answer_relevance: "回答是否紧扣用户问题。",
    groundedness: "回答是否受到检索证据支撑。",
    citation_coverage: "关键结论是否覆盖引用。",
    hallucination_risk: "回答中出现无依据内容的风险。",
    approval_checkpoint: "审批节点是否完整执行。",
    rule_compliance: "流程是否符合业务规则。",
    tool_correctness: "工具调用是否正确可靠。",
    latency: "本次运行的响应耗时表现。",
    latency_ms: "本次运行从开始到结束的耗时表现。",
    retrieval: "检索步骤是否召回了有用资料。",
    retrieval_quality: "检索结果的质量和可用性。",
    retrieval_score: "检索步骤的综合得分。",
    checkpoint_completion: "流程检查点是否按预期完成。",
    accuracy_score: "本次运行输出和业务目标的匹配程度。",
    compliance_score: "本次运行是否符合审批、规则和制度要求。",
    efficiency_score: "本次运行在耗时、步骤和资源使用上的表现。"
  };
  return descriptions[key] ?? "该评测项用于衡量本次运行的质量表现。";
}

function StructuredObjectView({ value }: { value: unknown }) {
  if (!value || typeof value !== "object") {
    return <p className="mt-3 rounded-md bg-white p-3 text-sm leading-6 text-muted">{String(value ?? "暂无裁判结论。")}</p>;
  }

  return (
    <div className="mt-3 space-y-3">
      {Object.entries(value as Record<string, unknown>).map(([key, item]) => (
        <div key={key} className="rounded-md border border-line bg-white p-3">
          <p className="text-xs font-medium text-muted">{judgeFieldLabel(key)}</p>
          {Array.isArray(item) ? (
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-6 text-muted">
              {item.map((entry, index) => (
                <li key={index}>{stringifyPayloadValue(entry)}</li>
              ))}
            </ul>
          ) : item && typeof item === "object" ? (
            <div className="mt-2 space-y-2">
              {Object.entries(item as Record<string, unknown>).map(([childKey, childValue]) => (
                <p key={childKey} className="text-sm leading-6 text-muted">
                  <span className="font-medium text-ink">{judgeFieldLabel(childKey)}：</span>
                  {stringifyPayloadValue(childValue)}
                </p>
              ))}
            </div>
          ) : (
            <p className="mt-2 text-sm leading-6 text-muted">{stringifyPayloadValue(item)}</p>
          )}
        </div>
      ))}
    </div>
  );
}

function judgeFieldLabel(key: string) {
  const labels: Record<string, string> = {
    summary: "裁判摘要",
    unsupported_claims: "无证据结论",
    threshold_tuning: "阈值建议",
    retrieval_improvement: "检索优化建议",
    prompt: "Prompt 建议",
    retrieval: "检索建议",
    regression: "回归建议"
  };
  return labels[key] ?? metricLabel(key);
}

function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-md border border-line bg-slate-50 p-4">
      <p className="text-sm font-semibold">{title}</p>
      <p className="mt-2 text-sm leading-6 text-muted">{description}</p>
    </div>
  );
}

function RawJsonTab({ bundle }: { bundle: RunBundle }) {
  return (
    <div className="p-5">
      <div className="mb-4 flex items-center gap-2">
        <FileJson className="h-4 w-4 text-accent" />
        <h3 className="text-base font-semibold">原始数据</h3>
      </div>
      <pre className="max-h-[620px] overflow-auto rounded-md bg-slate-950 p-4 text-xs leading-5 text-slate-100">
        {JSON.stringify(
          {
            run: bundle.detail,
            spans: bundle.spans,
            evidence: bundle.evidence,
            evaluation: bundle.evaluation
          },
          null,
          2
        )}
      </pre>
    </div>
  );
}

function Metric({ label, value, description }: { label: string; value: string; description: string }) {
  return (
    <div className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft" data-hint={description}>
      <p className="text-xs text-muted">{label}</p>
      <p className="mt-2 text-xl font-semibold">{value}</p>
    </div>
  );
}

function RiskBadge({ value }: { value: string }) {
  return (
    <span className={`rounded-md border px-2 py-1 text-xs font-semibold ${riskTone[value] ?? "border-line bg-slate-50 text-muted"}`}>
      {riskLabel(value)}
    </span>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-line bg-slate-50 p-3">
      <p className="text-xs text-muted">{label}</p>
      <p className="mt-1 truncate text-sm font-semibold">{value}</p>
    </div>
  );
}
