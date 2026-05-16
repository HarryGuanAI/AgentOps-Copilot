const baseUrl = process.env.AGENTOPS_VERIFY_BASE_URL ?? "http://localhost";
const apiBaseUrl = process.env.AGENTOPS_VERIFY_API_BASE_URL ?? `${baseUrl}/api/v1`;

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

async function fetchText(url) {
  const response = await fetch(url);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.text();
}

const pageHtml = (await fetchText(`${baseUrl}/overview`)).replace(/<!--.*?-->/g, "").replace(/\s+/g, " ");
assert(pageHtml.includes("运行健康总览"), "Overview 页面缺少运行健康总览");
assert(pageHtml.includes("Agent 风险排行"), "Overview 页面缺少 Agent 风险排行");
assert(pageHtml.includes("最近异常与待处理事项"), "Overview 页面缺少最近异常区域");
assert(pageHtml.includes("企业知识库 RAG 助手"), "Overview 页面缺少核心 RAG Agent");

const overview = await fetchJson(`${apiBaseUrl}/dashboard/overview`);
assert(overview.metrics?.total_runs >= 30, "Dashboard API 运行数不正确");
assert(overview.metrics?.high_risk_runs >= 1, "Dashboard API 缺少高风险 Run 指标");
assert(overview.metrics?.open_alerts >= 1, "Dashboard API 缺少 Open Alerts 指标");
assert(
  overview.agent_risk_ranking?.some((item) => item.agent?.id === "demo_agent_enterprise_rag"),
  "Dashboard API 缺少核心 RAG Agent 排行"
);
assert(
  overview.recent_issues?.some((item) => item.object_id === "demo_run_rag_shanghai_travel_hallucination"),
  "Dashboard API 最近异常缺少核心高风险 Run"
);

console.log("Overview demo verification passed.");
