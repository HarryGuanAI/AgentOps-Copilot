import { fetchJson } from "@/lib/api/client";
import type { AlertListResponse, AlertRuleListResponse, ReportListResponse } from "@/lib/types/alerts";

export async function getAlerts() {
  return fetchJson<AlertListResponse>("/v1/alerts?page_size=20", {
    cache: "no-store"
  });
}

export async function getAlertRules() {
  return fetchJson<AlertRuleListResponse>("/v1/alert-rules?page_size=20", {
    cache: "no-store"
  });
}

export async function getReports() {
  return fetchJson<ReportListResponse>("/v1/reports?page_size=20", {
    cache: "no-store"
  });
}
