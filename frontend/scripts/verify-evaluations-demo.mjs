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
assert(pageHtml.includes("评测中心"), "Evaluations 页面缺少中文页面标题");
assert(pageHtml.includes("explainable-card"), "Evaluations 页面缺少统一悬浮说明卡片样式");
assert(pageHtml.includes("data-hint="), "Evaluations 页面缺少悬浮解释内容");
assert(pageHtml.includes("数据集"), "Evaluations 页面缺少数据集区域");
assert(pageHtml.includes("评测任务"), "Evaluations 页面缺少评测任务区域");
assert(pageHtml.includes("样本库"), "Evaluations 页面缺少样本库区域");
assert(pageHtml.includes("评测对象关系"), "Evaluations 页面缺少评测概念说明");
assert(pageHtml.includes("data-role=\"dataset-select-link\""), "Dataset 卡片缺少可点击选择链接");
assert(pageHtml.includes("data-role=\"job-select-link\""), "Evaluation Job 卡片缺少可点击选择链接");
assert(pageHtml.includes("data-role=\"report-select-link\""), "Report 卡片缺少可点击选择链接");
assert(pageHtml.includes("data-role=\"case-source-link\""), "Dataset Case 缺少来源跳转或来源说明");
assert(pageHtml.includes("手动创建入口"), "样本库缺少手动创建入口说明");
assert(pageHtml.includes("自动创建入口"), "样本库缺少自动创建入口说明");
assert(pageHtml.includes("data-role=\"dataset-create-form\""), "Evaluations 页面缺少数据集创建表单");
assert(pageHtml.includes("data-role=\"case-create-form\""), "Evaluations 页面缺少手动样本创建表单");
assert(pageHtml.includes("data-role=\"case-from-run-form\""), "Evaluations 页面缺少从 Run 自动创建样本表单");
assert(pageHtml.includes("data-role=\"job-create-form\""), "Evaluations 页面缺少评测任务创建表单");
assert(pageHtml.includes("data-role=\"job-dataset-summary\""), "创建评测任务时缺少当前数据集说明");
assert(pageHtml.includes("data-role=\"job-agent-summary\""), "创建评测任务时缺少目标 Agent 和版本说明");
assert(pageHtml.includes("基于当前选中的数据集创建"), "创建评测任务时没有明确任务使用哪个数据集");
assert(pageHtml.includes("data-role=\"report-create-form\""), "Evaluations 页面缺少报告创建表单");
assert(pageHtml.includes("评测任务完成后，Worker 会自动生成报告"), "报告区域缺少自动生成说明");
assert(pageHtml.includes("生成当前评测报告"), "报告区域缺少按当前任务生成报告的入口");
assert(!pageHtml.includes("Markdown 报告正文"), "报告区域不应要求用户手写 Markdown 正文");
assert(pageHtml.includes("data-role=\"report-download-link\""), "Evaluations 页面缺少报告下载链接");
assert(pageHtml.includes("差旅报销高风险问答集"), "Evaluations 页面缺少核心 Dataset");
assert(pageHtml.includes("RAG v1 差旅报销回归评测"), "Evaluations 页面缺少核心 Evaluation Job");
assert(pageHtml.includes("样本级结果"), "Evaluations 页面缺少样本级结果区域");
assert(pageHtml.includes("总结评测任务"), "Evaluations 右侧诊断助手缺少评测快捷问题");
assert(pageHtml.includes("失败样本在哪里？"), "Evaluations 右侧诊断助手缺少失败样本快捷问题");
assert(pageHtml.includes("是否建议发布？"), "Evaluations 右侧诊断助手缺少发布建议快捷问题");

const datasets = await fetchJson(`${apiBaseUrl}/datasets?page_size=20`);
assert(datasets.items?.some((item) => item.id === "demo_dataset_travel_reimbursement_rag"), "Datasets API 缺少核心 Dataset");

const cases = await fetchJson(`${apiBaseUrl}/datasets/demo_dataset_travel_reimbursement_rag/cases?page_size=20`);
assert(cases.total >= 1, "Dataset Cases API 缺少样本");
assert(
  cases.items.some((item) => item.source_run_id === "demo_run_rag_shanghai_travel_hallucination"),
  "Dataset Cases API 缺少核心 Run 来源样本"
);

const jobs = await fetchJson(`${apiBaseUrl}/evaluation-jobs?page_size=20`);
assert(jobs.items?.some((item) => item.id === "demo_job_rag_v1_travel"), "Evaluation Jobs API 缺少核心评测任务");

const job = await fetchJson(`${apiBaseUrl}/evaluation-jobs/demo_job_rag_v1_travel`);
assert(job.status === "completed", "核心 Evaluation Job 状态不正确");
assert(job.pass_rate === "60.00", `核心 Evaluation Job 通过率不正确：${job.pass_rate}`);
assert(job.dataset?.id === "demo_dataset_travel_reimbursement_rag", "核心 Evaluation Job 缺少 Dataset 摘要");
assert(job.agent?.id === "demo_agent_enterprise_rag", "核心 Evaluation Job 缺少 Agent 摘要");

const results = await fetchJson(`${apiBaseUrl}/evaluation-jobs/demo_job_rag_v1_travel/case-results?page_size=20`);
assert(results.total >= 1, "Evaluation Case Results API 缺少样本级结果");
assert(
  results.items.some((item) => item.risk_level === "high" && item.metrics?.hallucination_risk === 88),
  "Evaluation Case Results API 缺少高风险样本指标"
);

console.log("Evaluations demo verification passed.");
