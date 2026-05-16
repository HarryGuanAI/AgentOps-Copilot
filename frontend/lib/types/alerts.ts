export type AlertAgentSummary = {
  id: string;
  name?: string | null;
  agent_type: "rag" | "workflow";
  environment: string;
};

export type AlertRunSummary = {
  id: string;
  trace_id: string;
  user_input: string;
  status: string;
  risk_level?: string | null;
  overall_score?: number | null;
};

export type AlertRuleSummary = {
  id: string;
  name: string;
  rule_type: string;
};

export type AlertItem = {
  id: string;
  agent_id?: string | null;
  run_id?: string | null;
  rule_id?: string | null;
  alert_type: string;
  severity: string;
  status: string;
  title: string;
  description: string;
  evidence: Record<string, unknown>;
  suggested_actions: string[];
  acknowledged_at?: string | null;
  resolved_at?: string | null;
  created_at: string;
  updated_at: string;
  agent?: AlertAgentSummary | null;
  run?: AlertRunSummary | null;
  rule?: AlertRuleSummary | null;
};

export type AlertListResponse = {
  items: AlertItem[];
  total: number;
  page: number;
  page_size: number;
};

export type AlertRuleItem = {
  id: string;
  name: string;
  rule_type: string;
  agent_id?: string | null;
  enabled: boolean;
  thresholds: Record<string, number | string>;
  window_minutes: number;
  severity: string;
  created_at: string;
  updated_at: string;
  agent?: AlertAgentSummary | null;
};

export type AlertRuleListResponse = {
  items: AlertRuleItem[];
  total: number;
  page: number;
  page_size: number;
};

export type ReportItem = {
  id: string;
  report_type: string;
  title: string;
  scope: Record<string, unknown>;
  content_markdown: string;
  agent_id?: string | null;
  run_id?: string | null;
  evaluation_job_id?: string | null;
  created_by: string;
  created_at: string;
  agent?: AlertAgentSummary | null;
  run?: AlertRunSummary | null;
  evaluation_job?: {
    id: string;
    name?: string | null;
    status: string;
    average_score?: string | null;
    pass_rate?: string | null;
  } | null;
};

export type ReportListResponse = {
  items: ReportItem[];
  total: number;
  page: number;
  page_size: number;
};
