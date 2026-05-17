import { fetchJson } from "@/lib/api/client";
import { demoModeQuery } from "@/lib/demo-mode";
import type { EvaluationItem, EvidenceItem, RunDetail, RunListResponse, SpanItem } from "@/lib/types/runs";

export async function getRuns({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<RunListResponse>(`/v1/runs?page_size=50&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function getHighRiskRagRuns({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<RunListResponse>(`/v1/runs?agent_type=rag&risk_level=high&page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function getRunDetail(runId: string) {
  return fetchJson<RunDetail>(`/v1/runs/${runId}`, { cache: "no-store" });
}

export async function getRunSpans(runId: string) {
  return fetchJson<SpanItem[]>(`/v1/runs/${runId}/spans`, { cache: "no-store" });
}

export async function getRunEvidence(runId: string) {
  return fetchJson<EvidenceItem[]>(`/v1/runs/${runId}/evidence`, { cache: "no-store" });
}

export async function getRunEvaluation(runId: string) {
  return fetchJson<EvaluationItem>(`/v1/runs/${runId}/evaluation`, { cache: "no-store" });
}

export async function getRunEvidenceOrEmpty(runId: string) {
  try {
    return await getRunEvidence(runId);
  } catch {
    return [];
  }
}

export async function getRunEvaluationOrNull(runId: string) {
  try {
    return await getRunEvaluation(runId);
  } catch {
    return null;
  }
}
