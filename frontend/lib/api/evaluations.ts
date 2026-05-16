import { fetchJson } from "@/lib/api/client";
import type {
  DatasetCaseListResponse,
  DatasetListResponse,
  EvaluationCaseResultListResponse,
  EvaluationJobItem,
  EvaluationJobListResponse
} from "@/lib/types/evaluations";

export async function getDatasets() {
  return fetchJson<DatasetListResponse>("/v1/datasets?page_size=20", {
    cache: "no-store"
  });
}

export async function getDatasetCases(datasetId: string) {
  return fetchJson<DatasetCaseListResponse>(`/v1/datasets/${datasetId}/cases?page_size=20`, {
    cache: "no-store"
  });
}

export async function getEvaluationJobs() {
  return fetchJson<EvaluationJobListResponse>("/v1/evaluation-jobs?page_size=20", {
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
