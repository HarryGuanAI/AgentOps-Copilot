import { fetchJson } from "@/lib/api/client";
import { demoModeQuery } from "@/lib/demo-mode";
import type { ReportListResponse } from "@/lib/types/reports";

export async function getReports({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<ReportListResponse>(`/v1/reports?page_size=20&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}
