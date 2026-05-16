import { fetchJson } from "@/lib/api/client";
import type { AgentItem, AgentListResponse, AgentVersionListResponse } from "@/lib/types/agents";

export async function getAgents() {
  return fetchJson<AgentListResponse>("/v1/agents?page_size=20", {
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
