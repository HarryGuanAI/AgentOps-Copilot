import { getRuns, getRunDetail, getRunEvaluation, getRunEvidence, getRunSpans } from "@/lib/api/runs";
import { RunsWorkbench } from "@/features/runs/runs-workbench";

export async function RunsPage({ searchParams }: { searchParams?: { run_id?: string } }) {
  const runs = await getRuns();
  const requestedRunId = searchParams?.run_id;
  const defaultRunId = runs.items.find((run) => run.id === "demo_run_rag_shanghai_travel_hallucination")?.id ?? runs.items[0]?.id;
  const selectedRunId = requestedRunId ? runs.items.find((run) => run.id === requestedRunId)?.id ?? defaultRunId : defaultRunId;

  const [detail, spans, evidence, evaluation] = selectedRunId
    ? await Promise.all([
        getRunDetail(selectedRunId),
        getRunSpans(selectedRunId),
        getRunEvidence(selectedRunId),
        getRunEvaluation(selectedRunId)
      ])
    : [null, [], [], null];

  return (
    <RunsWorkbench
      runs={runs.items}
      total={runs.total}
      initialBundle={detail && evaluation ? { detail, spans, evidence, evaluation } : null}
    />
  );
}
