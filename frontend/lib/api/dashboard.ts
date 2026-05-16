import { fetchJson } from "@/lib/api/client";
import type { DashboardOverview } from "@/lib/types/dashboard";

export async function getDashboardOverview() {
  return fetchJson<DashboardOverview>("/v1/dashboard/overview", {
    cache: "no-store"
  });
}
