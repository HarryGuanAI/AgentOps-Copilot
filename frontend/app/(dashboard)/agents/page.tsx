import { getAgent, getAgents, getAgentVersions } from "@/lib/api/agents";
import { AgentsPage } from "@/features/agents/agents-page";
import { isDemoModeEnabled } from "@/lib/server-demo-mode";

export default async function Page() {
  const demoModeEnabled = isDemoModeEnabled();
  const agents = await getAgents({ includeDemo: demoModeEnabled });
  const selectedAgentId = demoModeEnabled
    ? agents.items.find((item) => item.id === "demo_agent_enterprise_rag")?.id ?? agents.items[0]?.id
    : agents.items[0]?.id;
  const [selectedAgent, versions] = selectedAgentId
    ? await Promise.all([getAgent(selectedAgentId), getAgentVersions(selectedAgentId)])
    : [null, { items: [], total: 0, page: 1, page_size: 20 }];

  return <AgentsPage agents={agents.items} selectedAgent={selectedAgent} versions={versions.items} demoModeEnabled={demoModeEnabled} />;
}
