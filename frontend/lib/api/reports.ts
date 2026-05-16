import { fetchJson } from "@/lib/api/client";
import type { ReportListResponse } from "@/lib/types/reports";

export async function getReports() {
  return fetchJson<ReportListResponse>("/v1/reports?page_size=20", {
    cache: "no-store"
  });
}
