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
  await fetchText(`${baseUrl}/overview`, {
    headers: {
      Cookie: demoCookie
    }
  })
)
  .replace(/<!--.*?-->/g, "")
  .replace(/\s+/g, " ");
const realPageHtml = (await fetchText(`${baseUrl}/overview`)).replace(/<!--.*?-->/g, "").replace(/\s+/g, " ");
const overview = await fetchJson(`${apiBaseUrl}/dashboard/overview`);
const realOverview = await fetchJson(`${apiBaseUrl}/dashboard/overview?include_demo=false`);
const maxRiskTrend = overview.risk_trends.reduce(
  (currentMax, item) => (item.run_count > currentMax.run_count ? item : currentMax),
  overview.risk_trends[0]
);
const exampleTrend =
  overview.risk_trends.find((item) => item.risk_level === "medium") ??
  overview.risk_trends.find((item) => item.run_count > 0 && item.run_count < maxRiskTrend.run_count) ??
  maxRiskTrend;
const examplePercent = Math.min(100, Math.round((exampleTrend.run_count / Math.max(maxRiskTrend.run_count, 1)) * 100));
const expectedMaxTrendText = `最高分组为 ${maxRiskTrend.run_count} 次${riskLabel(maxRiskTrend.risk_level)}运行`;
const expectedExampleText = `例如${riskLabel(exampleTrend.risk_level)} ${exampleTrend.run_count} 次运行，进度约为 ${exampleTrend.run_count} / ${Math.max(maxRiskTrend.run_count, 1)}，约 ${examplePercent}%`;
const expectedTrendBadgeText = `${exampleTrend.run_count} / ${Math.max(maxRiskTrend.run_count, 1)}，约 ${examplePercent}%`;

assert(pageHtml.includes("运行健康总览"), "Overview 页面缺少运行健康总览");
assert(pageHtml.includes("演示功能已打开"), "Overview 页面左侧缺少演示功能打开说明");
assert(pageHtml.includes("关闭演示功能"), "Overview 页面左侧缺少关闭演示功能按钮");
assert(pageHtml.includes("Demo + 真实接入"), "Overview 页面缺少 Demo 与真实接入混合口径说明");
assert(pageHtml.includes("控制台状态"), "Overview 页面缺少状态标签说明");
assert(pageHtml.includes("演示与真实已接入"), "Overview 页面缺少总览接入状态");
assert(pageHtml.includes("鼠标悬停可查看指标含义"), "Overview 页面缺少指标提示说明");
assert(pageHtml.includes("当前筛选范围内记录的运行总量"), "Overview 页面缺少总运行数含义提示");
assert(pageHtml.includes("explainable-card"), "Overview 页面缺少统一悬浮说明卡片样式");
assert(pageHtml.includes("data-hint="), "Overview 页面缺少悬浮解释内容");
if (realOverview.recent_issues.length === 0) {
  assert(realPageHtml.includes("无最近异常与待处理"), "Overview 真实视图缺少最近异常空态卡片");
}
if (realOverview.agent_risk_ranking.some((item) => item.high_risk_runs === 0)) {
  assert(realPageHtml.includes("无高风险运行"), "Overview 真实视图中高风险为 0 时应显示明确的无高风险状态");
}
assert(!realPageHtml.includes("高风险 0"), "Overview 真实视图不应把高风险 0 显示成容易误解的风险标签");
assert(pageHtml.includes('data-layout="responsive-overview-metrics"'), "Overview 指标卡缺少自适应布局标记");
assert(pageHtml.includes('data-layout="adaptive-overview-panels"'), "Overview 主内容缺少自适应分栏布局标记");
assert(pageHtml.includes("进度条表示该风险等级的运行次数占当前最高分组运行次数的比例"), "Overview 风险趋势缺少进度条算法说明");
assert(pageHtml.includes(expectedMaxTrendText), "Overview 风险趋势缺少最大分组说明");
assert(pageHtml.includes(expectedExampleText), "Overview 风险趋势缺少百分比示例说明");
assert(pageHtml.includes(expectedTrendBadgeText), "Overview 风险趋势缺少次数与百分比标签");
assert(pageHtml.includes('data-risk-average-score="true"'), "Overview 风险趋势缺少独立平均分标签");
assert(pageHtml.includes("bg-amber-500") && pageHtml.includes("bg-red-500") && pageHtml.includes("bg-emerald-500"), "Overview 风险趋势缺少分层颜色");
assert(pageHtml.includes("需要处理"), "Overview 最近异常缺少需要处理状态");
assert(pageHtml.includes("仅供观察"), "Overview 最近异常缺少观察状态");
assert(pageHtml.includes("查看并处理"), "Overview 最近异常缺少处理入口提示");
assert(pageHtml.includes("/runs?run_id=demo_run_rag_shanghai_travel_hallucination"), "Overview 高风险运行缺少跳转链接");
assert(pageHtml.includes("打开诊断助手工作区"), "Overview 右侧诊断助手缺少全屏入口说明");
assert(pageHtml.includes("拖动左侧边缘可调整宽度"), "Overview 右侧诊断助手缺少拖拽宽度说明");
assert(pageHtml.includes("输入你想了解的问题"), "Overview 右侧诊断助手缺少自由对话输入框");
assert(pageHtml.includes("发送"), "Overview 右侧诊断助手缺少发送按钮");
assert(pageHtml.includes("清空对话"), "Overview 右侧诊断助手缺少清空对话按钮");
assert(pageHtml.includes("按 Enter 发送，Shift+Enter 换行"), "Overview 右侧诊断助手缺少键盘发送说明");
assert(pageHtml.includes('data-chat-scroll-anchor="true"'), "Overview 右侧诊断助手缺少自动滚动锚点");
assert(pageHtml.includes("总结当前系统状态"), "Overview 右侧诊断助手缺少快捷连续对话问题");
assert(pageHtml.includes("聊天记录保存在当前浏览器"), "Overview 右侧诊断助手缺少长期聊天说明");
assert(pageHtml.includes("Agent 风险排行"), "Overview 页面缺少 Agent 风险排行");
assert(pageHtml.includes("最近异常与待处理事项"), "Overview 页面缺少最近异常区域");
assert(pageHtml.includes("企业知识库 RAG 助手"), "Overview 页面缺少核心 RAG Agent");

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

function riskLabel(value) {
  const labels = {
    high: "高风险",
    medium: "中风险",
    low: "低风险",
    unknown: "未评估"
  };
  return labels[value] ?? value;
}
