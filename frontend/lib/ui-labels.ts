const riskLabels: Record<string, string> = {
  critical: "紧急风险",
  high: "高风险",
  medium: "中风险",
  warning: "需关注",
  info: "普通提醒",
  low: "低风险",
  unknown: "未评估"
};

const statusLabels: Record<string, string> = {
  success: "已成功",
  warning: "需关注",
  failed: "已失败",
  pending: "待处理",
  queued: "排队中",
  running: "运行中",
  completed: "已完成",
  passed: "已通过",
  open: "待处理",
  acknowledged: "已确认",
  resolved: "已解决",
  active: "启用中",
  inactive: "未启用",
  enabled: "已启用",
  disabled: "已停用",
  executed: "已执行"
};

const agentTypeLabels: Record<string, string> = {
  rag: "知识库问答",
  workflow: "业务流程"
};

const spanTypeLabels: Record<string, string> = {
  request: "接收问题",
  intent: "识别意图",
  retrieval: "检索资料",
  generation: "生成回答",
  citation_check: "引用核验",
  evaluation: "自动评测",
  tool_call: "工具调用",
  workflow_node: "流程节点",
  approval: "审批检查"
};

const evidenceTypeLabels: Record<string, string> = {
  retrieved_doc: "检索证据",
  citation_mapping: "引用映射",
  unsupported_claim: "无证据结论",
  evaluation_metric: "评测指标"
};

const metricLabels: Record<string, string> = {
  answer_relevance: "回答相关性",
  groundedness: "证据支撑度",
  citation_coverage: "引用覆盖率",
  hallucination_risk: "幻觉风险",
  response_accuracy: "回答准确性",
  retrieval_relevance: "检索相关性",
  refusal_appropriateness: "拒答合理性",
  approval_checkpoint: "审批检查点",
  rule_compliance: "规则合规性",
  task_completion: "任务完成度",
  tool_correctness: "工具调用正确性",
  step_order: "步骤顺序",
  risk_compliance: "风险合规",
  accuracy: "准确性",
  retrieval_efficiency: "检索效率",
  latency: "响应耗时",
  latency_ms: "响应耗时",
  retrieval: "检索表现",
  retrieval_quality: "检索质量",
  retrieval_score: "检索得分",
  checkpoint_completion: "检查点完整性",
  accuracy_score: "准确性得分",
  compliance_score: "合规性得分",
  efficiency_score: "效率得分"
};

const objectTypeLabels: Record<string, string> = {
  run: "运行",
  alert: "告警",
  report: "报告",
  evaluation_job: "评测任务"
};

const sourceLabels: Record<string, string> = {
  custom: "手动维护",
  from_run: "来自运行",
  manual: "手动创建",
  test: "测试数据",
  api: "API 创建",
  copilot: "诊断助手"
};

const actionTypeLabels: Record<string, string> = {
  add_to_regression_dataset: "加入回归测试集"
};

const reportTypeLabels: Record<string, string> = {
  diagnosis: "诊断报告",
  comparison: "对比报告",
  weekly: "周报"
};

export function riskLabel(value?: string | null) {
  return labelFrom(riskLabels, value);
}

export function statusLabel(value?: string | null) {
  return labelFrom(statusLabels, value);
}

export function agentTypeLabel(value?: string | null) {
  return labelFrom(agentTypeLabels, value);
}

export function spanTypeLabel(value?: string | null) {
  return labelFrom(spanTypeLabels, value);
}

export function evidenceTypeLabel(value?: string | null) {
  return labelFrom(evidenceTypeLabels, value);
}

export function metricLabel(value?: string | null) {
  return labelFrom(metricLabels, value);
}

export function objectTypeLabel(value?: string | null) {
  return labelFrom(objectTypeLabels, value);
}

export function sourceLabel(value?: string | null) {
  return labelFrom(sourceLabels, value);
}

export function actionTypeLabel(value?: string | null) {
  return labelFrom(actionTypeLabels, value);
}

export function reportTypeLabel(value?: string | null) {
  return labelFrom(reportTypeLabels, value);
}

export function readableText(value?: string | null) {
  if (!value) {
    return "";
  }

  return value
    .replace(/\brag demo case (\d+)\b/gi, "知识库回归样本 $1")
    .replace(/\bworkflow demo case (\d+)\b/gi, "流程回归样本 $1")
    .replace(/\bworker\b/g, "后台任务")
    .replace(/\bTrace\b/g, "运行轨迹")
    .replace(/\bEvidence\b/g, "证据")
    .replace(/\bEvaluation\b/g, "评测")
    .replace(/\bEvaluations\b/g, "评测")
    .replace(/\bRun\b/g, "运行")
    .replace(/\bRuns\b/g, "运行")
    .replace(/\bCopilot\b/g, "诊断助手")
    .replace(/\bWorkflow\b/g, "流程");
}

function labelFrom(labels: Record<string, string>, value?: string | null) {
  if (!value) {
    return "-";
  }
  return labels[value] ?? value;
}
