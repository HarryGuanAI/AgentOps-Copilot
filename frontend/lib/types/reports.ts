import type { AlertAgentSummary, AlertRunSummary } from "@/lib/types/alerts";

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
