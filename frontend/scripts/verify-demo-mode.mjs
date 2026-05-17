const baseUrl = process.env.AGENTOPS_VERIFY_BASE_URL ?? "http://localhost";
const apiBaseUrl = process.env.AGENTOPS_VERIFY_API_BASE_URL ?? `${baseUrl}/api/v1`;
const demoCookie = "agentops-demo-mode=on";

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function fetchJson(url) {
  const response = await fetch(url);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.json();
}

async function fetchText(url, init) {
  const response = await fetch(url, init);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.text();
}

const closedAgentsHtml = (await fetchText(`${baseUrl}/agents`)).replace(/<!--.*?-->/g, "").replace(/\s+/g, " ");
assert(closedAgentsHtml.includes("演示功能已关闭"), "关闭演示模式下缺少状态说明");
assert(closedAgentsHtml.includes("打开演示功能"), "关闭演示模式下缺少打开演示功能按钮");
assert(closedAgentsHtml.includes("真实接入配置"), "关闭演示模式下缺少真实接入配置说明");
assert(!closedAgentsHtml.includes("企业知识库 RAG 助手"), "关闭演示模式下不应展示 Demo RAG Agent");
assert(!closedAgentsHtml.includes("企业业务流程 Agent"), "关闭演示模式下不应展示 Demo Workflow Agent");

const openAgentsHtml = (
  await fetchText(`${baseUrl}/agents`, {
    headers: {
      Cookie: demoCookie
    }
  })
)
  .replace(/<!--.*?-->/g, "")
  .replace(/\s+/g, " ");
assert(openAgentsHtml.includes("演示功能已打开"), "打开演示模式下缺少状态说明");
assert(openAgentsHtml.includes("关闭演示功能"), "打开演示模式下缺少关闭演示功能按钮");
assert(openAgentsHtml.includes("企业知识库 RAG 助手"), "打开演示模式下缺少 Demo RAG Agent");
assert(openAgentsHtml.includes("企业业务流程 Agent"), "打开演示模式下缺少 Demo Workflow Agent");

const realAgents = await fetchJson(`${apiBaseUrl}/agents?include_demo=false&page_size=100`);
assert(Array.isArray(realAgents.items), "真实 Agent API 返回格式不正确");
assert(realAgents.items.every((item) => !item.id.startsWith("demo_")), "关闭演示 API 不应返回 demo_ Agent");
assert(realAgents.items.every((item) => item.environment !== "demo"), "关闭演示 API 不应返回 demo 环境 Agent");
assert(
  realAgents.items.every((item) => !["test", "sdk_verify"].includes(item.environment)),
  "关闭演示 API 不应返回历史测试或 SDK 验证 Agent"
);
assert(
  realAgents.items.every((item) =>
    item.health.recent_runs.some((run) => !run.trace_id.startsWith("trace_probe_"))
  ),
  "关闭演示 API 不应返回只有探针 Trace 的 Agent"
);
assert(realAgents.total === 2, `关闭演示 API 应只返回 2 个真实接入 Agent，实际为 ${realAgents.total}`);

const mixedAgents = await fetchJson(`${apiBaseUrl}/agents?include_demo=true&page_size=100`);
assert(mixedAgents.items.some((item) => item.id === "demo_agent_enterprise_rag"), "打开演示 API 缺少 Demo Agent");
assert(
  mixedAgents.items.length >= realAgents.items.length,
  "打开演示 API 应同时保留真实接入 Agent 与 Demo Agent"
);

const realOverview = await fetchJson(`${apiBaseUrl}/dashboard/overview?include_demo=false`);
assert(
  realOverview.agent_risk_ranking.every((item) => !item.agent.id.startsWith("demo_")),
  "关闭演示 Overview 不应返回 demo_ Agent 排行"
);
assert(
  realOverview.recent_issues.every((item) => !item.object_id.startsWith("demo_")),
  "关闭演示 Overview 不应返回 demo_ 最近事项"
);

const realDatasets = await fetchJson(`${apiBaseUrl}/datasets?include_demo=false&page_size=100`);
assert(
  realDatasets.items.every((item) => !isTestOrDemoRecord(item)),
  "关闭演示 Datasets 不应返回 demo/test/Phase 测试数据集"
);

const realEvaluationJobs = await fetchJson(`${apiBaseUrl}/evaluation-jobs?include_demo=false&page_size=100`);
assert(
  realEvaluationJobs.items.every((item) => !isTestOrDemoRecord(item) && !isTestOrDemoRecord(item.dataset)),
  "关闭演示 Evaluation Jobs 不应返回 demo/test/Phase 测试任务"
);

const realReports = await fetchJson(`${apiBaseUrl}/reports?include_demo=false&page_size=100`);
assert(
  realReports.items.every((item) => !isTestOrDemoRecord(item) && !String(item.title ?? "").includes("Phase")),
  "关闭演示 Reports 不应返回 demo/test/Phase 测试报告"
);

function isTestOrDemoRecord(item) {
  if (!item) {
    return false;
  }
  const text = `${item.id ?? ""} ${item.name ?? ""} ${item.title ?? ""} ${item.description ?? ""}`;
  return (
    text.includes("demo_") ||
    text.includes("test_") ||
    text.includes("Phase") ||
    item.metadata?.source === "test" ||
    item.metadata?.source === "demo"
  );
}

console.log("Demo mode verification passed.");
