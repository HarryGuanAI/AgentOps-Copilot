import { fetchJson } from "@/lib/api/client";
import { demoModeQuery } from "@/lib/demo-mode";
import type { DashboardOverview } from "@/lib/types/dashboard";

export async function getDashboardOverview({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<DashboardOverview>(`/v1/dashboard/overview?${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}
