import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "../..");
const guidePath = path.join(repoRoot, "docs/real-agent-integration-guide.md");
const readmePath = path.join(repoRoot, "README.md");

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function readUtf8(filePath) {
  return readFile(filePath, "utf8");
}

const [guide, readme] = await Promise.all([readUtf8(guidePath), readUtf8(readmePath)]);

const requiredGuideSnippets = [
  "Enterprise RAG Assistant",
  "企业采购申请与审批 Agent",
  "AGENTOPS_ENDPOINT",
  "http://host.docker.internal/api/v1/ingest/traces",
  "X-AgentOps-Api-Key",
  "integration_type",
  "retrieval",
  "generation",
  "evidence",
  "citation",
  "workflow_node",
  "tool_call",
  "approval",
  "checkpoint",
  "token",
  "estimated_cost",
  "AgentOps 不可用时",
  "/agents",
  "/runs",
  "/overview",
  "演示功能"
];

for (const snippet of requiredGuideSnippets) {
  assert(guide.includes(snippet), `真实 Agent 接入指南缺少内容：${snippet}`);
}

assert(
  guide.includes("agent_type: rag") && guide.includes("agent_type: workflow"),
  "真实 Agent 接入指南需要明确两个 Agent 类型"
);
assert(
  guide.includes("environment: dev") && guide.includes("agent_version: v1"),
  "真实 Agent 接入指南需要明确环境和版本口径"
);
assert(
  readme.includes("docs/real-agent-integration-guide.md"),
  "README 需要链接真实 Agent 接入指南"
);

console.log("Real agent integration docs verification passed.");
