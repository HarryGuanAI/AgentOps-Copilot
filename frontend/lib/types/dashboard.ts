export type DashboardAgentSummary = {
  id: string;
  name: string;
  agent_type: "rag" | "workflow";
  environment: string;
};

export type DashboardOverview = {
  metrics: {
    total_runs: number;
    success_rate: number;
    average_score: number | null;
    high_risk_runs: number;
    open_alerts: number;
    average_latency_ms: number;
    total_tokens: number;
    estimated_cost: string;
  };
  risk_trends: Array<{
    risk_level: string;
    run_count: number;
    average_score: number | null;
  }>;
  agent_risk_ranking: Array<{
    agent: DashboardAgentSummary;
    total_runs: number;
    high_risk_runs: number;
    open_alerts: number;
    average_score: number | null;
  }>;
  recent_issues: Array<{
    object_type: "alert" | "run";
    object_id: string;
    title: string;
    severity: string;
    status: string;
    agent?: DashboardAgentSummary | null;
    created_at: string;
  }>;
};
