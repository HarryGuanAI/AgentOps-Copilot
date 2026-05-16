import { AlertTriangle, Clock, FileJson, ShieldAlert } from "lucide-react";

import { getHighRiskRagRuns, getRunDetail, getRunEvaluation, getRunEvidence, getRunSpans } from "@/lib/api/runs";
import type { EvaluationItem, EvidenceItem, RunDetail, RunListItem, SpanItem } from "@/lib/types/runs";

const riskTone: Record<string, string> = {
  high: "bg-red-50 text-danger border-red-200",
  medium: "bg-amber-50 text-warning border-amber-200",
  low: "bg-emerald-50 text-success border-emerald-200"
};

export async function RunsPage() {
  const runs = await getHighRiskRagRuns();
  const selectedRunId = runs.items[0]?.id;

  const [detail, spans, evidence, evaluation] = selectedRunId
    ? await Promise.all([
        getRunDetail(selectedRunId),
        getRunSpans(selectedRunId),
        getRunEvidence(selectedRunId),
        getRunEvaluation(selectedRunId)
      ])
    : [null, [], [], null];

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">Runs</h1>
          <p className="mt-2 text-sm text-muted">默认展示 RAG 高风险运行，优先打开第一条核心演示链路。</p>
        </div>
        <div className="rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft">
          <p className="text-xs text-muted">当前筛选</p>
          <p className="mt-1 text-sm font-semibold">RAG / high / Demo 全量</p>
        </div>
      </header>

      <div className="grid grid-cols-[420px_minmax(0,1fr)] gap-5">
        <RunList runs={runs.items} total={runs.total} selectedRunId={selectedRunId} />
        {detail && evaluation ? (
          <TraceDetail run={detail} spans={spans} evidence={evidence} evaluation={evaluation} />
        ) : (
          <div className="rounded-lg border border-line bg-white p-6 shadow-soft">暂无高风险 RAG 运行。</div>
        )}
      </div>
    </section>
  );
}

function RunList({ runs, total, selectedRunId }: { runs: RunListItem[]; total: number; selectedRunId?: string }) {
  return (
    <aside className="rounded-lg border border-line bg-white shadow-soft">
      <div className="border-b border-line px-4 py-3">
        <p className="text-sm font-semibold">运行列表</p>
        <p className="mt-1 text-xs text-muted">共 {total} 条符合条件的运行</p>
      </div>
      <div className="divide-y divide-line">
        {runs.map((run) => (
          <article key={run.id} className={run.id === selectedRunId ? "bg-blue-50/70 p-4" : "p-4"}>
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
          </article>
        ))}
      </div>
    </aside>
  );
}

function TraceDetail({
  run,
  spans,
  evidence,
  evaluation
}: {
  run: RunDetail;
  spans: SpanItem[];
  evidence: EvidenceItem[];
  evaluation: EvaluationItem;
}) {
  const unsupportedClaims = evidence.filter((item) => item.evidence_type === "unsupported_claim");

  return (
    <article className="space-y-5">
      <section className="rounded-lg border border-line bg-white p-5 shadow-soft">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-medium uppercase text-muted">Trace Detail</p>
            <h2 className="mt-2 text-xl font-semibold leading-8">{run.user_input}</h2>
          </div>
          <div className="flex items-center gap-2">
            <RiskBadge value={run.risk_level ?? "unknown"} />
            <span className="rounded-md border border-line px-2 py-1 text-xs font-medium">总分 {run.overall_score}</span>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-4 gap-3 text-sm">
          <Info label="Agent" value={run.agent.name} />
          <Info label="版本" value={run.agent_version?.version ?? "-"} />
          <Info label="Trace ID" value={run.trace_id} />
          <Info label="告警" value={`${run.alert_count} 条`} />
        </div>
      </section>

      <section className="grid grid-cols-[1fr_320px] gap-5">
        <div className="rounded-lg border border-line bg-white p-5 shadow-soft">
          <div className="mb-4 flex items-center gap-2">
            <Clock className="h-4 w-4 text-accent" />
            <h3 className="text-base font-semibold">Trace 时间线</h3>
          </div>
          <div className="space-y-3">
            {spans.map((span) => (
              <div key={span.id} className="grid grid-cols-[120px_1fr_72px] items-center gap-3 rounded-md border border-line bg-slate-50 px-3 py-2">
                <span className="text-xs font-medium text-muted">{span.span_type}</span>
                <span className="text-sm font-medium">{span.name}</span>
                <span className="text-right text-xs text-muted">{span.latency_ms ?? 0} ms</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-line bg-white p-5 shadow-soft">
          <div className="mb-4 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-danger" />
            <h3 className="text-base font-semibold">Evaluation</h3>
          </div>
          <div className="space-y-3">
            {Object.entries(evaluation.metrics).map(([key, value]) => (
              <div key={key}>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-muted">{key}</span>
                  <span className="font-semibold">{value}</span>
                </div>
                <div className="h-2 rounded-full bg-slate-100">
                  <div className="h-2 rounded-full bg-accent" style={{ width: `${Math.min(value, 100)}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="grid grid-cols-2 gap-5">
        <div className="rounded-lg border border-line bg-white p-5 shadow-soft">
          <div className="mb-4 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-warning" />
            <h3 className="text-base font-semibold">Evidence</h3>
          </div>
          <div className="space-y-3">
            {evidence.map((item) => (
              <div key={item.id} className={item.evidence_type === "unsupported_claim" ? "rounded-md border border-red-200 bg-red-50 p-3" : "rounded-md border border-line bg-slate-50 p-3"}>
                <p className="text-xs font-medium text-muted">{item.evidence_type}</p>
                <p className="mt-1 text-sm font-semibold">{item.title}</p>
                <p className="mt-1 text-sm leading-6 text-muted">{item.summary}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-line bg-white p-5 shadow-soft">
          <div className="mb-4 flex items-center gap-2">
            <FileJson className="h-4 w-4 text-accent" />
            <h3 className="text-base font-semibold">Raw JSON 摘要</h3>
          </div>
          <pre className="max-h-80 overflow-auto rounded-md bg-slate-950 p-4 text-xs leading-5 text-slate-100">
            {JSON.stringify(
              {
                run_id: run.id,
                unsupported_claims: unsupportedClaims.map((item) => item.summary),
                judge_output: evaluation.judge_output
              },
              null,
              2
            )}
          </pre>
        </div>
      </section>
    </article>
  );
}

function RiskBadge({ value }: { value: string }) {
  return (
    <span className={`rounded-md border px-2 py-1 text-xs font-semibold ${riskTone[value] ?? "border-line bg-slate-50 text-muted"}`}>
      {value}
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

