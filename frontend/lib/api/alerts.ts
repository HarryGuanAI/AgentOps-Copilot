import { fetchJson } from "@/lib/api/client";
import { demoModeQuery } from "@/lib/demo-mode";
import type { AlertListResponse, AlertRuleListResponse, ReportListResponse } from "@/lib/types/alerts";

export async function getAlerts({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<AlertListResponse>(`/v1/alerts?page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function getAlertRules({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<AlertRuleListResponse>(`/v1/alert-rules?page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function getReports({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<ReportListResponse>(`/v1/reports?page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}
