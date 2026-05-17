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
assert(pageHtml.includes("当前范围（固定）"), "Overview 页面左侧缺少固定范围说明");
assert(pageHtml.includes("当前看板使用固定 Demo 数据口径"), "Overview 页面缺少范围不可点击说明");
assert(pageHtml.includes("控制台状态"), "Overview 页面缺少状态标签说明");
assert(pageHtml.includes("总览已接入"), "Overview 页面缺少总览接入状态");
assert(pageHtml.includes("鼠标悬停可查看指标含义"), "Overview 页面缺少指标提示说明");
assert(pageHtml.includes("当前筛选范围内记录的运行总量"), "Overview 页面缺少总运行数含义提示");
assert(pageHtml.includes("进度条表示该风险等级的运行次数占当前最高分组运行次数的比例"), "Overview 风险趋势缺少进度条算法说明");
assert(pageHtml.includes("最高分组为 56 次未评估运行"), "Overview 风险趋势缺少最大分组说明");
assert(pageHtml.includes("例如中风险 15 次运行，进度约为 15 / 56"), "Overview 风险趋势缺少示例说明");
assert(pageHtml.includes("查看并处理"), "Overview 最近异常缺少处理入口提示");
assert(pageHtml.includes("/runs?run_id=demo_run_rag_shanghai_travel_hallucination"), "Overview 高风险运行缺少跳转链接");
assert(pageHtml.includes("打开诊断助手工作区"), "Overview 右侧诊断助手缺少全屏入口说明");
assert(pageHtml.includes("拖动左侧边缘可调整宽度"), "Overview 右侧诊断助手缺少拖拽宽度说明");
assert(pageHtml.includes("输入你想了解的问题"), "Overview 右侧诊断助手缺少自由对话输入框");
assert(pageHtml.includes("发送"), "Overview 右侧诊断助手缺少发送按钮");
assert(pageHtml.includes("总结当前系统状态"), "Overview 右侧诊断助手缺少快捷连续对话问题");
assert(pageHtml.includes("聊天记录保存在当前浏览器"), "Overview 右侧诊断助手缺少长期聊天说明");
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
