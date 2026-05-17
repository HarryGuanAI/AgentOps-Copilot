const baseUrl = process.env.AGENTOPS_VERIFY_BASE_URL ?? "http://localhost";
const apiBaseUrl = process.env.AGENTOPS_VERIFY_API_BASE_URL ?? `${baseUrl}/api/v1`;
const demoCookie = "agentops-demo-mode=on";

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function fetchJson(url, init) {
  const response = await fetch(url, init);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.json();
}

async function fetchText(url, init) {
  const response = await fetch(url, init);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.text();
}

const pageHtml = (
  await fetchText(`${baseUrl}/alerts`, {
    headers: {
      Cookie: demoCookie
    }
  })
)
  .replace(/<!--.*?-->/g, "")
  .replace(/\s+/g, " ");
assert(pageHtml.includes("告警中心"), "Alerts 页面缺少中文页面标题");
assert(pageHtml.includes("explainable-card"), "Alerts 页面缺少统一悬浮说明卡片样式");
assert(pageHtml.includes("data-hint="), "Alerts 页面缺少悬浮解释内容");
assert(pageHtml.includes("待处理告警"), "Alerts 页面缺少中文待处理指标");
assert(pageHtml.includes("紧急告警"), "Alerts 页面缺少中文紧急指标");
assert(pageHtml.includes("启用规则"), "Alerts 页面缺少启用规则指标");
assert(pageHtml.includes("报告数量"), "Alerts 页面缺少中文报告指标");
assert(pageHtml.includes("告警不是高风险本身"), "Alerts 页面缺少告警与高风险关系说明");
assert(pageHtml.includes("高风险运行是评测结果"), "Alerts 页面缺少高风险运行定义");
assert(pageHtml.includes("告警是规则触发后的处理事项"), "Alerts 页面缺少告警定义");
assert(pageHtml.includes("状态为 open"), "Alerts 页面缺少待处理告警状态解释");
assert(pageHtml.includes("严重级别为 critical"), "Alerts 页面缺少紧急告警级别解释");
assert(pageHtml.includes("当前正在运行的告警规则"), "Alerts 页面缺少启用规则解释");
assert(pageHtml.includes("规则在哪里设置"), "Alerts 页面缺少规则设置位置说明");
assert(pageHtml.includes("修改规则入口"), "Alerts 页面缺少规则修改入口说明");
assert(pageHtml.includes("PATCH /api/v1/alert-rules/{rule_id}"), "Alerts 页面缺少规则 API 修改路径");
assert(pageHtml.includes("告警处理队列"), "Alerts 页面缺少告警处理队列");
assert(pageHtml.includes("规则阈值"), "Alerts 页面缺少规则阈值区域");
assert(pageHtml.includes("RAG 高幻觉风险比例升高"), "Alerts 页面缺少核心告警");
assert(pageHtml.includes("上海差旅住宿报销异常诊断报告"), "Alerts 页面缺少关联报告摘要");
assert(pageHtml.includes("为什么触发？"), "Alerts 右侧诊断助手缺少触发原因快捷问题");
assert(pageHtml.includes("优先级怎么排？"), "Alerts 右侧诊断助手缺少优先级快捷问题");
assert(pageHtml.includes("如何处理告警？"), "Alerts 右侧诊断助手缺少处理建议快捷问题");

const alerts = await fetchJson(`${apiBaseUrl}/alerts?status=open&page_size=20`);
assert(alerts.items?.some((item) => item.id === "demo_alert_rag_amount_missing_citation"), "Alerts API 缺少核心告警");
const alert = await fetchJson(`${apiBaseUrl}/alerts/demo_alert_rag_amount_missing_citation`);
assert(alert.status === "open", `核心告警状态不正确：${alert.status}`);
assert(alert.agent?.id === "demo_agent_enterprise_rag", "核心告警缺少 Agent 摘要");
assert(alert.run?.id === "demo_run_rag_shanghai_travel_hallucination", "核心告警缺少 Run 摘要");
assert(alert.rule?.id === "demo_rule_hallucination_risk", "核心告警缺少规则摘要");

const rules = await fetchJson(`${apiBaseUrl}/alert-rules?page_size=20`);
assert(rules.items?.some((item) => item.id === "demo_rule_hallucination_risk"), "Alert Rules API 缺少高幻觉风险规则");

const reports = await fetchJson(`${apiBaseUrl}/reports?page_size=20`);
assert(reports.items?.some((item) => item.id === "demo_report_shanghai_diagnosis"), "Reports API 缺少核心诊断报告");

const acknowledged = await fetchJson(`${apiBaseUrl}/alerts/demo_alert_rag_amount_missing_citation`, {
  method: "PATCH",
  headers: {
    "Content-Type": "application/json"
  },
  body: JSON.stringify({ status: "acknowledged" })
});
assert(acknowledged.status === "acknowledged", "告警确认状态更新失败");
assert(acknowledged.acknowledged_at, "告警确认时间未写入");

const reopened = await fetchJson(`${apiBaseUrl}/alerts/demo_alert_rag_amount_missing_citation`, {
  method: "PATCH",
  headers: {
    "Content-Type": "application/json"
  },
  body: JSON.stringify({ status: "open" })
});
assert(reopened.status === "open", "告警状态未恢复 open");
assert(reopened.acknowledged_at === null, "告警确认时间未清空");

console.log("Alerts demo verification passed.");
