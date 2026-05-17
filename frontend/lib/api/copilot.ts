import { fetchJson } from "@/lib/api/client";
import type {
  CopilotActionConfirmResult,
  CopilotSessionList,
  CopilotSessionMessages,
  RunDiagnosis
} from "@/lib/types/copilot";

const BROWSER_API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "/api";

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

export async function getCopilotSessions() {
  return fetchJson<CopilotSessionList>("/v1/copilot/sessions", {
    cache: "no-store"
  });
}

export async function getCopilotSessionMessages(sessionId: string) {
  return fetchJson<CopilotSessionMessages>(`/v1/copilot/sessions/${sessionId}/messages`, {
    cache: "no-store"
  });
}

export async function streamCopilotSessionMessages(
  sessionId: string,
  question: string,
  handlers: {
    onMessageDelta?: (delta: string) => void;
    onEvidenceRefs?: (items: unknown[]) => void;
    onActionCreated?: (action: unknown) => void;
    onDone?: (data: Record<string, unknown>) => void;
  },
  signal?: AbortSignal
) {
  const response = await fetch(`${BROWSER_API_BASE}/v1/copilot/sessions/${sessionId}/messages:stream`, {
    method: "POST",
    body: JSON.stringify({ question }),
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    signal
  });

  if (!response.ok || !response.body) {
    throw new Error(`SSE 请求失败：${response.status}`);
  }

  await readSseStream(response, handlers);
}

export async function streamCopilotSystemChat(
  payload: {
    question: string;
    scope: Record<string, unknown>;
    sessionId?: string | null;
    includeDemo: boolean;
  },
  handlers: {
    onMessageDelta?: (delta: string) => void;
    onEvidenceRefs?: (items: unknown[]) => void;
    onActionCreated?: (action: unknown) => void;
    onDone?: (data: Record<string, unknown>) => void;
  },
  signal?: AbortSignal
) {
  const response = await fetch(`${BROWSER_API_BASE}/v1/copilot/messages:stream`, {
    method: "POST",
    body: JSON.stringify({
      question: payload.question,
      scope: payload.scope,
      session_id: payload.sessionId,
      include_demo: payload.includeDemo
    }),
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    signal
  });

  if (!response.ok || !response.body) {
    throw new Error(`SSE 请求失败：${response.status}`);
  }

  await readSseStream(response, handlers);
}

async function readSseStream(
  response: Response,
  handlers: {
    onMessageDelta?: (delta: string) => void;
    onEvidenceRefs?: (items: unknown[]) => void;
    onActionCreated?: (action: unknown) => void;
    onDone?: (data: Record<string, unknown>) => void;
  }
) {
  if (!response.body) {
    return;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";
    for (const eventBlock of events) {
      dispatchSseEvent(eventBlock, handlers);
    }
  }

  if (buffer.trim()) {
    dispatchSseEvent(buffer, handlers);
  }
}

function dispatchSseEvent(
  eventBlock: string,
  handlers: {
    onMessageDelta?: (delta: string) => void;
    onEvidenceRefs?: (items: unknown[]) => void;
    onActionCreated?: (action: unknown) => void;
    onDone?: (data: Record<string, unknown>) => void;
  }
) {
  const event = eventBlock
    .split("\n")
    .find((line) => line.startsWith("event: "))
    ?.slice("event: ".length);
  const dataText = eventBlock
    .split("\n")
    .filter((line) => line.startsWith("data: "))
    .map((line) => line.slice("data: ".length))
    .join("\n");
  const data = dataText ? JSON.parse(dataText) : {};

  if (event === "message_delta") {
    handlers.onMessageDelta?.(data.delta ?? "");
  }
  if (event === "evidence_refs") {
    handlers.onEvidenceRefs?.(data.items ?? []);
  }
  if (event === "action_created") {
    handlers.onActionCreated?.(data);
  }
  if (event === "done") {
    handlers.onDone?.(data);
  }
}
