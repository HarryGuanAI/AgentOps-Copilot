export type DatasetItem = {
  id: string;
  name: string;
  agent_type: "rag" | "workflow";
  description?: string | null;
  case_count: number;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type DatasetListResponse = {
  items: DatasetItem[];
  total: number;
  page: number;
  page_size: number;
};

export type DatasetCaseItem = {
  id: string;
  dataset_id: string;
  agent_type: "rag" | "workflow";
  input_payload: Record<string, unknown>;
  expected_behavior: string;
  evaluation_criteria: string[];
  source_run_id?: string | null;
  tags: string[];
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type DatasetCaseListResponse = {
  items: DatasetCaseItem[];
  total: number;
  page: number;
  page_size: number;
};

export type EvaluationJobItem = {
  id: string;
  name: string;
  dataset_id: string;
  agent_id: string;
  agent_version_id?: string | null;
  status: string;
  trigger_type: string;
  pass_rate?: string | null;
  average_score?: string | null;
  failed_case_count: number;
  risk_summary: Record<string, number>;
  summary: Record<string, unknown>;
  error_message?: string | null;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
  dataset: {
    id: string;
    name?: string | null;
  };
  agent: {
    id: string;
    name?: string | null;
    agent_type: "rag" | "workflow";
    environment: string;
  };
  agent_version?: {
    id: string;
    version: string;
    model_name?: string | null;
  } | null;
};

export type EvaluationJobListResponse = {
  items: EvaluationJobItem[];
  total: number;
  page: number;
  page_size: number;
};

export type EvaluationCaseResultItem = {
  id: string;
  job_id: string;
  dataset_case_id: string;
  status: string;
  score: number;
  risk_level: string;
  metrics: Record<string, number>;
  actual_output: Record<string, unknown>;
  judge_output: Record<string, unknown>;
  suggestions: Record<string, unknown>;
  created_at: string;
  dataset_case: DatasetCaseItem;
};

export type EvaluationCaseResultListResponse = {
  items: EvaluationCaseResultItem[];
  total: number;
  page: number;
  page_size: number;
};
