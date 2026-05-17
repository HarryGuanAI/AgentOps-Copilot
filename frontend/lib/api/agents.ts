import { fetchJson } from "@/lib/api/client";
import { demoModeQuery } from "@/lib/demo-mode";
import type { AgentItem, AgentListResponse, AgentVersionListResponse } from "@/lib/types/agents";

export async function getAgents({ includeDemo = true }: { includeDemo?: boolean } = {}) {
  return fetchJson<AgentListResponse>(`/v1/agents?page_size=100&${demoModeQuery(includeDemo)}`, {
    cache: "no-store"
  });
}

export async function getAgent(agentId: string) {
  return fetchJson<AgentItem>(`/v1/agents/${agentId}`, {
    cache: "no-store"
  });
}

export async function getAgentVersions(agentId: string) {
  return fetchJson<AgentVersionListResponse>(`/v1/agents/${agentId}/versions?page_size=20`, {
    cache: "no-store"
  });
}
