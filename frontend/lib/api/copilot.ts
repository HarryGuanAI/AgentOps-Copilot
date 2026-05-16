import { fetchJson } from "@/lib/api/client";
import type { RunDiagnosis } from "@/lib/types/copilot";

export async function diagnoseRun(runId: string, question?: string) {
  return fetchJson<RunDiagnosis>("/v1/copilot/run-diagnosis", {
    method: "POST",
    body: JSON.stringify({ run_id: runId, question }),
    cache: "no-store"
  });
}
