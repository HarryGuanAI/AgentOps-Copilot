import { fetchJson } from "@/lib/api/client";
import type { CopilotActionConfirmResult, CopilotSessionMessages, RunDiagnosis } from "@/lib/types/copilot";

export async function diagnoseRun(runId: string, question?: string) {
  return fetchJson<RunDiagnosis>("/v1/copilot/run-diagnosis", {
    method: "POST",
    body: JSON.stringify({ run_id: runId, question }),
    cache: "no-store"
  });
}

export async function confirmAddToRegressionDataset(runId: string, actionId?: string | null) {
  return fetchJson<CopilotActionConfirmResult>("/v1/copilot/actions/add-to-regression-dataset:confirm", {
    method: "POST",
    body: JSON.stringify({ run_id: runId, action_id: actionId }),
    cache: "no-store"
  });
}

export async function getCopilotSessionMessages(sessionId: string) {
  return fetchJson<CopilotSessionMessages>(`/v1/copilot/sessions/${sessionId}/messages`, {
    cache: "no-store"
  });
}
