import { fetchJson } from "@/lib/api/client";
import { demoModeQuery } from "@/lib/demo-mode";
import type { ReportItem, ReportListResponse } from "@/lib/types/reports";

export async function getReports({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<ReportListResponse>(`/v1/reports?page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function createReport(payload: {
  report_type: string;
  title: string;
  scope: Record<string, unknown>;
  content_markdown: string;
  agent_id?: string | null;
  run_id?: string | null;
  evaluation_job_id?: string | null;
  created_by?: string;
}) {
  return fetchJson<ReportItem>("/v1/reports", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
