import { getRuns, getRunDetail, getRunEvaluationOrNull, getRunEvidenceOrEmpty, getRunSpans } from "@/lib/api/runs";
import { RunsWorkbench } from "@/features/runs/runs-workbench";
import type { EvaluationItem, EvidenceItem, RunDetail, SpanItem } from "@/lib/types/runs";

type RunBundle = {
  detail: RunDetail;
  spans: SpanItem[];
  evidence: EvidenceItem[];
  evaluation: EvaluationItem | null;
};

export async function RunsPage({ searchParams, demoModeEnabled = true }: { searchParams?: { run_id?: string }; demoModeEnabled?: boolean }) {
  const runs = await getRuns({ includeDemo: demoModeEnabled });
  const requestedRunId = searchParams?.run_id;
  const defaultRunId = demoModeEnabled
    ? runs.items.find((run) => run.id === "demo_run_rag_shanghai_travel_hallucination")?.id ?? runs.items[0]?.id
    : runs.items[0]?.id;
  const selectedRunId = requestedRunId ?? defaultRunId;

  const bundle = selectedRunId ? await loadRunBundle(selectedRunId, defaultRunId) : null;
  const detail = bundle?.detail ?? null;

  const visibleRuns =
    detail && !runs.items.some((run) => run.id === detail.id)
      ? [
          {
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
          },
          ...runs.items
        ]
      : runs.items;

  return (
    <RunsWorkbench
      runs={visibleRuns}
      total={runs.total}
      initialBundle={bundle}
    />
  );
}

async function loadRunBundle(runId: string, fallbackRunId?: string): Promise<RunBundle | null> {
  try {
    const [detail, spans, evidence, evaluation] = await Promise.all([
      getRunDetail(runId),
      getRunSpans(runId),
      getRunEvidenceOrEmpty(runId),
      getRunEvaluationOrNull(runId)
    ]);
    return { detail, spans, evidence, evaluation };
  } catch {
    if (!fallbackRunId || fallbackRunId === runId) {
      return null;
    }
    return loadRunBundle(fallbackRunId);
  }
}
