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

const pageHtml = (
  await fetchText(`${baseUrl}/agents`, {
    headers: {
      Cookie: demoCookie
    }
  })
)
  .replace(/<!--.*?-->/g, "")
  .replace(/\s+/g, " ");
assert(pageHtml.includes("Agent 健康矩阵"), "Agents 页面缺少健康矩阵");
assert(pageHtml.includes("当前数据范围"), "Agents 页面缺少明确的数据范围说明");
assert(pageHtml.includes("负责人："), "Agents 页面缺少负责人字段解释");
assert(pageHtml.includes("版本 ID："), "Agents 页面缺少版本 ID 解释");
assert(pageHtml.includes("版本列表展示该 Agent 通过 Trace 上报过的版本"), "Agents 页面缺少版本列表解释");
assert(pageHtml.includes("explainable-card"), "Agents 页面缺少统一悬浮说明卡片样式");
assert(pageHtml.includes("data-hint="), "Agents 页面缺少悬浮解释内容");
assert(!pageHtml.includes("Phase "), "Agents 页面不应展示开发阶段代号");
assert(!pageHtml.includes("未设置负责人"), "Agents 页面不应展示含义不清的负责人占位文案");
assert(pageHtml.includes("企业知识库 RAG 助手"), "Agents 页面缺少 RAG Agent");
assert(pageHtml.includes("企业业务流程 Agent"), "Agents 页面缺少 Workflow Agent");
assert(pageHtml.includes("demo_version_rag_v2") || pageHtml.includes("v2"), "Agents 页面缺少当前版本信息");

const agents = await fetchJson(`${apiBaseUrl}/agents?page_size=20`);
assert(agents.items?.some((item) => item.id === "demo_agent_enterprise_rag"), "Agents API 缺少核心 RAG Agent");
const ragAgent = await fetchJson(`${apiBaseUrl}/agents/demo_agent_enterprise_rag`);
assert(ragAgent.current_version?.id === "demo_version_rag_v2", "Agent 详情缺少当前版本");
assert(ragAgent.health?.high_risk_runs >= 1, "Agent 详情缺少高风险 Run 摘要");

const versions = await fetchJson(`${apiBaseUrl}/agents/demo_agent_enterprise_rag/versions?page_size=20`);
assert(versions.items?.some((item) => item.id === "demo_version_rag_v1"), "Agent Versions API 缺少 v1");
assert(versions.items?.some((item) => item.id === "demo_version_rag_v2" && item.is_active), "Agent Versions API 缺少活跃 v2");

const health = await fetchJson(`${apiBaseUrl}/agents/demo_agent_enterprise_rag/health`);
assert(health.recent_runs?.some((item) => item.id), "Agent Health API 缺少最近运行");

console.log("Agents demo verification passed.");
