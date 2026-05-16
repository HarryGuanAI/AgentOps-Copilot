const baseUrl = process.env.AGENTOPS_VERIFY_BASE_URL ?? "http://localhost";
const apiBaseUrl = process.env.AGENTOPS_VERIFY_API_BASE_URL ?? `${baseUrl}/api/v1`;
const coreRunId = process.env.AGENTOPS_VERIFY_RUN_ID ?? "demo_run_rag_shanghai_travel_hallucination";

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.json();
}

async function fetchText(url) {
  const response = await fetch(url);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.text();
}

await fetchJson(`${apiBaseUrl}/copilot/run-diagnosis`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ run_id: coreRunId })
});

const pageHtml = (await fetchText(`${baseUrl}/copilot`)).replace(/<!--.*?-->/g, "").replace(/\s+/g, " ");
assert(pageHtml.includes("Copilot 诊断工作区"), "Copilot 页面缺少诊断工作区标题");
assert(pageHtml.includes("Prompt Library"), "Copilot 页面缺少 Prompt Library");
assert(pageHtml.includes("Evidence / Actions"), "Copilot 页面缺少 Evidence / Actions 面板");
assert(pageHtml.includes("加入回归测试集"), "Copilot 页面缺少建议动作");
assert(pageHtml.includes("650 元"), "Copilot 页面缺少核心无证据金额结论");

const sessions = await fetchJson(`${apiBaseUrl}/copilot/sessions`);
assert(sessions.items?.some((item) => item.scope?.run_id === coreRunId), "Copilot Sessions API 缺少核心 Run 会话");
const latestCoreSession = sessions.items.find((item) => item.scope?.run_id === coreRunId);
assert(latestCoreSession.message_count >= 2, "Copilot 会话摘要缺少消息计数");
assert(latestCoreSession.pending_action_count >= 1, "Copilot 会话摘要缺少 pending action 计数");
assert(latestCoreSession.last_message_preview.includes("高风险"), "Copilot 会话摘要缺少高风险诊断预览");

const sessionMessages = await fetchJson(`${apiBaseUrl}/copilot/sessions/${latestCoreSession.id}/messages`);
assert(sessionMessages.messages?.some((message) => message.role === "assistant"), "Copilot 会话详情缺少 assistant 消息");
assert(sessionMessages.actions?.some((action) => action.summary === "加入回归测试集"), "Copilot 会话详情缺少回归测试集动作");

console.log("Copilot demo verification passed.");
