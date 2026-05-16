export type AgentSummary = {
  id: string;
  name: string;
  agent_type: "rag" | "workflow";
  environment: string;
};

export type AgentVersionSummary = {
  id: string;
  version: string;
  model_name?: string | null;
};

export type RunListItem = {
  id: string;
  trace_id: string;
  user_input: string;
  input_summary?: string | null;
  status: string;
  risk_level?: string | null;
  overall_score?: number | null;
  failure_reason?: string | null;
  started_at: string;
  latency_ms?: number | null;
  total_tokens?: number | null;
  estimated_cost?: string | null;
  alert_count: number;
  agent: AgentSummary;
  agent_version?: AgentVersionSummary | null;
};

export type RunListResponse = {
  items: RunListItem[];
  total: number;
  page: number;
  page_size: number;
};

export type RunDetail = RunListItem & {
  source: string;
  ended_at?: string | null;
  metadata: Record<string, unknown>;
};

export type SpanItem = {
  id: string;
  span_id: string;
  parent_span_id?: string | null;
  span_type: string;
  name: string;
  status: string;
  started_at: string;
  ended_at?: string | null;
  latency_ms?: number | null;
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown>;
  error_payload?: Record<string, unknown> | null;
  metadata: Record<string, unknown>;
};

export type EvidenceItem = {
  id: string;
  evidence_type: string;
  title: string;
  summary?: string | null;
  payload: Record<string, unknown>;
  created_at: string;
};

export type EvaluationItem = {
  id: string;
  evaluation_type: string;
  status: string;
  score: number;
  risk_level: string;
  metrics: Record<string, number>;
  judge_output: Record<string, unknown>;
  suggestions: Record<string, unknown>;
  model_name?: string | null;
  created_at: string;
};

