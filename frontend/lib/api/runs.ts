import { fetchJson } from "@/lib/api/client";
import type { EvaluationItem, EvidenceItem, RunDetail, RunListResponse, SpanItem } from "@/lib/types/runs";

export async function getRuns() {
  return fetchJson<RunListResponse>("/v1/runs?page_size=50", {
    cache: "no-store"
  });
}

export async function getHighRiskRagRuns() {
  return fetchJson<RunListResponse>("/v1/runs?agent_type=rag&risk_level=high&page_size=20", {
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
