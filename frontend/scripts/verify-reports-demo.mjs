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
  await fetchText(`${baseUrl}/evaluations`, {
    headers: {
      Cookie: demoCookie
    }
  })
)
  .replace(/<!--.*?-->/g, "")
  .replace(/\s+/g, " ");
assert(pageHtml.includes("报告"), "Evaluations 页面缺少报告区域");
assert(pageHtml.includes("上海差旅住宿报销异常诊断报告"), "报告区域缺少核心诊断报告");
assert(pageHtml.includes("RAG v1 vs v2 版本对比报告"), "报告区域缺少版本对比报告");

const reports = await fetchJson(`${apiBaseUrl}/reports?page_size=20`);
assert(reports.items?.some((item) => item.id === "demo_report_shanghai_diagnosis"), "Reports API 缺少核心诊断报告");
const report = await fetchJson(`${apiBaseUrl}/reports/demo_report_shanghai_diagnosis`);
assert(report.content_markdown?.startsWith("# 上海差旅住宿报销异常诊断报告"), "Report 详情 Markdown 不正确");
assert(report.run?.id === "demo_run_rag_shanghai_travel_hallucination", "Report 详情缺少关联 Run");

console.log("Reports demo verification passed.");
