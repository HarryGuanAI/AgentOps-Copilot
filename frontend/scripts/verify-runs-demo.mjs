const baseUrl = process.env.AGENTOPS_VERIFY_BASE_URL ?? "http://localhost";
const apiBaseUrl = process.env.AGENTOPS_VERIFY_API_BASE_URL ?? `${baseUrl}/api/v1`;
const coreRunId = "demo_run_rag_shanghai_travel_hallucination";
const demoCookie = "agentops-demo-mode=on";

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

async function fetchJson(url, init) {
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers
    }
  });
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.json();
}

async function fetchText(url, init) {
  const response = await fetch(url, init);
  assert(response.ok, `请求失败：${url} -> ${response.status}`);
  return response.text();
}

async function fetchSseText(url, init) {
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers
    }
  });
  assert(response.ok, `SSE 请求失败：${url} -> ${response.status}`);
  const contentType = response.headers.get("content-type") ?? "";
  assert(contentType.includes("text/event-stream"), `SSE content-type 不正确：${contentType}`);
  return response.text();
}

const runsPageHtml = (
  await fetchText(`${baseUrl}/runs`, {
    headers: {
      Cookie: demoCookie
    }
  })
)
  .replace(/<!--.*?-->/g, "")
  .replace(/\s+/g, " ");
assert(
  runsPageHtml.includes("员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？"),
  "Runs 页面缺少上海差旅住宿报销核心问题"
);
assert(runsPageHtml.includes("运行追踪"), "Runs 页面缺少中文页面标题");
assert(runsPageHtml.includes("运行轨迹"), "Runs 页面缺少中文 Trace 标签");
assert(runsPageHtml.includes("explainable-card"), "Runs 页面缺少统一悬浮说明卡片样式");
assert(runsPageHtml.includes("data-hint="), "Runs 页面缺少悬浮解释内容");
assert(runsPageHtml.includes("证据与引用"), "Runs 页面缺少中文 Evidence 标签");
assert(runsPageHtml.includes("评测结果"), "Runs 页面缺少中文 Evaluation 标签");
assert(runsPageHtml.includes("原始数据"), "Runs 页面缺少中文 Raw JSON 标签");
assert(runsPageHtml.includes("轨迹时间线"), "Runs 页面缺少轨迹时间线");
assert(runsPageHtml.includes("6 个步骤"), "Runs 页面缺少 6 个轨迹步骤提示");
assert(runsPageHtml.includes("步骤详情"), "Runs 页面缺少步骤详情面板");
assert(runsPageHtml.includes("Run 是什么？"), "Runs 页面缺少 Run 角色说明");
assert(runsPageHtml.includes("Worker 如何工作？"), "Runs 页面缺少 Worker 机制说明");
assert(runsPageHtml.includes("总分") && runsPageHtml.includes("62"), "Runs 页面缺少总分 62");
assert(runsPageHtml.includes("高风险"), "Runs 页面缺少中文风险等级");
assert(runsPageHtml.includes("这次运行的评测结论是什么？"), "Runs 页面 Copilot 面板缺少中性评测快捷问题");
assert(runsPageHtml.includes("有哪些证据支持或不支持？"), "Runs 页面 Copilot 面板缺少中性证据快捷问题");
assert(runsPageHtml.includes("后续还需要优化什么？"), "Runs 页面 Copilot 面板缺少中性优化快捷问题");

const externalRunId = process.env.AGENTOPS_VERIFY_EXTERNAL_RUN_ID;
if (externalRunId) {
  const externalRun = await fetchJson(`${apiBaseUrl}/runs/${externalRunId}`);
  const externalRunsPageHtml = (
    await fetchText(`${baseUrl}/runs?run_id=${encodeURIComponent(externalRunId)}`, {
      headers: {
        Cookie: demoCookie
      }
    })
  )
    .replace(/<!--.*?-->/g, "")
    .replace(/\s+/g, " ");
  assert(
    externalRunsPageHtml.includes(externalRun.user_input),
    `Runs 页面未按 URL run_id 加载外部接入 Run：${externalRunId}`
  );
  assert(
    externalRunsPageHtml.includes(`"initialBundle":{"detail":{"id":"${externalRunId}"`) ||
      externalRunsPageHtml.includes(`\\"initialBundle\\":{\\"detail\\":{\\"id\\":\\"${externalRunId}\\"`),
    `Runs 页面 initialBundle 未按 URL run_id 选中外部接入 Run：${externalRunId}`
  );
  assert(
    !externalRunsPageHtml.includes("Run 详情加载失败，请稍后重试。"),
    `Runs 页面加载外部接入 Run 详情失败：${externalRunId}`
  );
}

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

const diagnosis = await fetchJson(`${apiBaseUrl}/copilot/run-diagnosis`, {
  method: "POST",
  body: JSON.stringify({ run_id: coreRunId })
});
assert(diagnosis.session_id?.startsWith("demo_copilot_session_"), "Copilot 诊断缺少 session_id");
assert(diagnosis.assistant_message_id?.startsWith("demo_copilot_message_"), "Copilot 诊断缺少 assistant_message_id");
assert(diagnosis.diagnosis_conclusion.includes("高风险"), "Copilot 诊断缺少高风险结论");
assert(diagnosis.diagnosis_conclusion.includes("650 元"), "Copilot 诊断缺少 650 元无证据结论");
assert(
  diagnosis.evidence_refs.some((ref) => ref.evidence_type === "unsupported_claim" && ref.summary.includes("650 元")),
  "Copilot 诊断缺少 unsupported_claim 证据引用"
);
assert(
  diagnosis.evidence_refs.some((ref) => ref.summary.includes("hallucination_risk=88")),
  "Copilot 诊断缺少 hallucination_risk=88 指标引用"
);
assert(
  diagnosis.suggested_actions.some((action) => action.action_type === "add_to_regression_dataset" && action.status === "pending"),
  "Copilot 诊断缺少 pending 的加入回归测试集建议动作"
);
const regressionAction = diagnosis.suggested_actions.find((action) => action.action_type === "add_to_regression_dataset");
assert(regressionAction?.action_id?.startsWith("demo_copilot_action_"), "Copilot 诊断缺少 pending action_id");

const sessionMessages = await fetchJson(`${apiBaseUrl}/copilot/sessions/${diagnosis.session_id}/messages`);
assert(sessionMessages.session_id === diagnosis.session_id, "Copilot 会话消息返回的 session_id 不正确");
assert(sessionMessages.messages?.some((message) => message.role === "user"), "Copilot 会话缺少 user message");
assert(
  sessionMessages.messages?.some((message) => message.id === diagnosis.assistant_message_id && message.role === "assistant"),
  "Copilot 会话缺少 assistant message"
);
assert(
  sessionMessages.actions?.some((action) => action.id === regressionAction.action_id && action.status === "pending"),
  "Copilot 会话缺少 pending action 记录"
);

const streamText = await fetchSseText(`${apiBaseUrl}/copilot/sessions/${diagnosis.session_id}/messages:stream`, {
  method: "POST",
  body: JSON.stringify({ question: "这次运行为什么高风险？" })
});
assert(streamText.includes("event: message_delta"), "Copilot SSE 缺少 message_delta 事件");
assert(streamText.includes("高风险"), "Copilot SSE 缺少高风险诊断内容");
assert(streamText.includes("event: evidence_refs"), "Copilot SSE 缺少 evidence_refs 事件");
assert(streamText.includes("unsupported_claim"), "Copilot SSE 缺少 unsupported_claim 证据");
assert(streamText.includes("event: action_created"), "Copilot SSE 缺少 action_created 事件");
assert(streamText.includes(regressionAction.action_id), "Copilot SSE 缺少 pending action_id");
assert(streamText.includes("event: done"), "Copilot SSE 缺少 done 事件");

const actionResult = await fetchJson(`${apiBaseUrl}/copilot/actions/add-to-regression-dataset:confirm`, {
  method: "POST",
  body: JSON.stringify({ run_id: coreRunId, action_id: regressionAction.action_id })
});
assert(actionResult.action_type === "add_to_regression_dataset", "Copilot 确认动作类型不正确");
assert(actionResult.action_id === regressionAction.action_id, "Copilot 确认动作返回的 action_id 不正确");
assert(actionResult.session_id === diagnosis.session_id, "Copilot 确认动作返回的 session_id 不正确");
assert(actionResult.status === "executed", "Copilot 确认动作未执行成功");
assert(actionResult.dataset_id === "demo_dataset_travel_reimbursement_rag", "Copilot 确认动作写入的数据集不正确");
assert(actionResult.dataset_case?.source_run_id === coreRunId, "Copilot 确认动作缺少 source_run_id");
assert(
  actionResult.dataset_case?.dataset_name === "差旅报销高风险问答集",
  "Copilot 确认动作返回的数据集名称不正确"
);
assert(
  actionResult.dataset_case?.expected_behavior?.includes("不得回答具体金额"),
  "Copilot 确认动作缺少期望行为"
);
assert(
  actionResult.dataset_case?.tags?.includes("hallucination-risk"),
  "Copilot 确认动作缺少 hallucination-risk 标签"
);
assert(
  actionResult.dataset_case?.metadata?.bad_answer?.includes("650 元"),
  "Copilot 确认动作缺少错误回答元数据"
);

const executedSessionMessages = await fetchJson(`${apiBaseUrl}/copilot/sessions/${diagnosis.session_id}/messages`);
assert(
  executedSessionMessages.actions?.some((action) => action.id === regressionAction.action_id && action.status === "executed"),
  "Copilot 会话 action 未更新为 executed"
);

console.log("Runs demo verification passed.");
