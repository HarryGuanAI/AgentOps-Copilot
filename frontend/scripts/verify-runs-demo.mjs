const baseUrl = process.env.AGENTOPS_VERIFY_BASE_URL ?? "http://localhost";
const apiBaseUrl = process.env.AGENTOPS_VERIFY_API_BASE_URL ?? `${baseUrl}/api/v1`;
const coreRunId = "demo_run_rag_shanghai_travel_hallucination";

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

const runsPageHtml = (await fetchText(`${baseUrl}/runs`)).replace(/<!--.*?-->/g, "").replace(/\s+/g, " ");
assert(
  runsPageHtml.includes("员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？"),
  "Runs 页面缺少上海差旅住宿报销核心问题"
);
assert(runsPageHtml.includes("Trace 时间线"), "Runs 页面缺少 Trace 时间线");
assert(runsPageHtml.includes("6 个步骤"), "Runs 页面缺少 6 个 Trace 步骤提示");
assert(runsPageHtml.includes("Span 详情"), "Runs 页面缺少 Span 详情面板");
assert(runsPageHtml.includes("总分") && runsPageHtml.includes("62"), "Runs 页面缺少总分 62");
assert(runsPageHtml.includes("high"), "Runs 页面缺少 high 风险等级");

const runs = await fetchJson(`${apiBaseUrl}/runs?agent_type=rag&risk_level=high&page_size=5`);
assert(Array.isArray(runs.items), "Runs API 返回格式不正确");
assert(
  runs.items.some((run) => run.id === coreRunId),
  "Runs API 未返回核心 RAG 高风险案例"
);

const spans = await fetchJson(`${apiBaseUrl}/runs/${coreRunId}/spans`);
assert(spans.length === 6, `核心案例 Span 数量应为 6，实际为 ${spans.length}`);
for (const spanType of ["request", "intent", "retrieval", "generation", "citation_check", "evaluation"]) {
  assert(spans.some((span) => span.span_type === spanType), `核心案例缺少 ${spanType} Span`);
}

const evidence = await fetchJson(`${apiBaseUrl}/runs/${coreRunId}/evidence`);
assert(
  evidence.some(
    (item) => item.evidence_type === "unsupported_claim" && `${item.summary ?? ""} ${item.title ?? ""}`.includes("650")
  ),
  "Evidence API 缺少 650 元/天无证据结论"
);

const evaluation = await fetchJson(`${apiBaseUrl}/runs/${coreRunId}/evaluation`);
assert(evaluation.score === 62, `Evaluation 总分应为 62，实际为 ${evaluation.score}`);
assert(evaluation.risk_level === "high", `Evaluation 风险等级应为 high，实际为 ${evaluation.risk_level}`);
assert(
  evaluation.metrics?.hallucination_risk === 88,
  `hallucination_risk 应为 88，实际为 ${evaluation.metrics?.hallucination_risk}`
);

console.log("Runs demo verification passed.");
