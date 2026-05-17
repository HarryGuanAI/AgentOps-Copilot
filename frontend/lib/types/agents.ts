export type AgentVersionItem = {
  id: string;
  agent_id: string;
  version: string;
  model_name?: string | null;
  prompt_hash?: string | null;
  config: Record<string, unknown>;
  is_active: boolean;
  release_notes?: string | null;
  created_at: string;
  updated_at: string;
};

export type AgentHealth = {
  agent_id: string;
  total_runs: number;
  success_rate: number;
  average_score: number | null;
  high_risk_runs: number;
  open_alerts: number;
  average_latency_ms: number;
  total_tokens: number;
  estimated_cost: string;
  recent_runs: Array<{
    id: string;
    trace_id: string;
    user_input: string;
    status: string;
    risk_level?: string | null;
    overall_score?: number | null;
    started_at: string;
  }>;
};

export type AgentItem = {
  id: string;
  name: string;
  agent_type: "rag" | "workflow";
  environment: string;
  status: string;
  owner?: string | null;
  integration_type: string;
  last_seen_at?: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  current_version?: AgentVersionItem | null;
  health: AgentHealth;
};

export type AgentListResponse = {
  items: AgentItem[];
  total: number;
  page: number;
  page_size: number;
};

export type AgentVersionListResponse = {
  items: AgentVersionItem[];
  total: number;
  page: number;
  page_size: number;
};
