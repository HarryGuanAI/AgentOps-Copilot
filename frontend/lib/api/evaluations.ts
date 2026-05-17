import { fetchJson } from "@/lib/api/client";
import { demoModeQuery } from "@/lib/demo-mode";
import type {
  DatasetCaseItem,
  DatasetCaseListResponse,
  DatasetItem,
  DatasetListResponse,
  EvaluationCaseResultListResponse,
  EvaluationJobItem,
  EvaluationJobListResponse
} from "@/lib/types/evaluations";

export async function getDatasets({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<DatasetListResponse>(`/v1/datasets?page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function getDatasetCases(datasetId: string) {
  return fetchJson<DatasetCaseListResponse>(`/v1/datasets/${datasetId}/cases?page_size=20`, {
    cache: "no-store"
  });
}

export async function getEvaluationJobs({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<EvaluationJobListResponse>(`/v1/evaluation-jobs?page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function getEvaluationJob(jobId: string) {
  return fetchJson<EvaluationJobItem>(`/v1/evaluation-jobs/${jobId}`, {
    cache: "no-store"
  });
}

export async function getEvaluationCaseResults(jobId: string) {
  return fetchJson<EvaluationCaseResultListResponse>(`/v1/evaluation-jobs/${jobId}/case-results?page_size=20`, {
    cache: "no-store"
  });
}

export async function createDataset(payload: {
  name: string;
  agent_type: "rag" | "workflow";
  description?: string;
  metadata?: Record<string, unknown>;
}) {
  return fetchJson<DatasetItem>("/v1/datasets", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function createDatasetCase(
  datasetId: string,
  payload: {
    input_payload: Record<string, unknown>;
    expected_behavior: string;
    evaluation_criteria?: string[];
    tags?: string[];
    metadata?: Record<string, unknown>;
  }
) {
  return fetchJson<DatasetCaseItem>(`/v1/datasets/${datasetId}/cases`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function createDatasetCaseFromRun(
  datasetId: string,
  payload: {
    run_id: string;
    expected_behavior?: string;
    tags?: string[];
    metadata?: Record<string, unknown>;
  }
) {
  return fetchJson<DatasetCaseItem>(`/v1/datasets/${datasetId}/cases:from-run`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function createEvaluationJob(payload: {
  name: string;
  dataset_id: string;
  agent_id: string;
  agent_version_id?: string | null;
  trigger_type?: string;
}) {
  return fetchJson<EvaluationJobItem>("/v1/evaluation-jobs", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
