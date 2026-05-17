import { readFileSync } from "node:fs";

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
assert(pageHtml.includes("平均分来自平台评测结果"), "Agents 页面缺少平均分来源说明");
assert(pageHtml.includes("没有评测结果时，诊断助手暂不能生成运行诊断报告"), "Agents 页面缺少未评估对诊断影响的说明");
assert(pageHtml.includes("版本号来自 Agent 每次 Trace 上报的 agent_version 字段"), "Agents 页面缺少版本来源说明");
assert(pageHtml.includes("Agent 升级后应上报新的 agent_version"), "Agents 页面缺少版本升级上报说明");
assert(pageHtml.includes("explainable-card"), "Agents 页面缺少统一悬浮说明卡片样式");
assert(pageHtml.includes("data-hint="), "Agents 页面缺少悬浮解释内容");
assert(!pageHtml.includes("版本卡片展示一次可识别的 Agent 版本"), "版本卡片不应与版本列表同时弹出说明");
for (const noisyHint of ["当前版本：", "平均分：", "成功率：", "高风险：", "模型名称：", "Prompt 指纹"]) {
  assert(!pageHtml.includes(`data-hint="${noisyHint}`), `小指标不应弹出详细说明：${noisyHint}`);
}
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

const globalCss = readFileSync(new URL("../styles/globals.css", import.meta.url), "utf8");
assert(globalCss.includes("transition-delay: 2s"), "Tooltip should wait about 2 seconds before appearing");
assert(globalCss.includes("background: #ffffff"), "Tooltip should use a white background");
assert(globalCss.includes("color: #0f172a"), "Tooltip should use dark text on white background");

console.log("Agents demo verification passed.");
