# 数据模型

## 设计目标

AgentOps Copilot 使用 PostgreSQL 作为主数据库，采用“结构化字段 + JSONB 证据载荷”的混合模型。

设计目标：

- 支持 Overview、Runs、Trace Detail、Evaluations、Alerts、Agents 和 Copilot 页面查询。
- 支持按 Agent、版本、时间、状态、风险等级、分数、失败原因等维度筛选和聚合。
- 保存完整 Trace 证据，便于回放、评测和 Copilot 诊断。
- 保持第一版模型清晰，避免过早引入复杂事件溯源或多租户模型。

## 存储边界

结构化字段用于：

- 筛选、排序、分页。
- Dashboard 聚合。
- 表关联。
- 状态流转。
- 常用指标统计。

JSONB 字段用于：

- LLM messages。
- 检索文档片段。
- 工具参数和工具返回值。
- LangGraph 状态快照。
- 模型裁判输出。
- Copilot 证据引用上下文。
- 未来扩展字段。

原则：**需要频繁查询和聚合的字段结构化；主要用于回放和解释的证据放 JSONB。**

## 枚举值

### agent_type

- `rag`
- `workflow`

### environment

- `demo`
- `staging`
- `production`

### run_status

- `success`
- `warning`
- `failed`
- `pending`

### span_type

- `request`
- `intent`
- `retrieval`
- `generation`
- `citation_check`
- `evaluation`
- `tool_call`
- `workflow_node`
- `approval`
- `middleware`

### risk_level

- `low`
- `medium`
- `high`

### evaluation_status

- `passed`
- `warning`
- `failed`

### evaluation_job_status

- `queued`
- `running`
- `completed`
- `failed`

### alert_status

- `open`
- `acknowledged`
- `resolved`

### alert_severity

- `info`
- `warning`
- `critical`

### report_type

- `evaluation`
- `diagnosis`
- `version_comparison`

### copilot_message_role

- `user`
- `assistant`
- `system`

## 核心关系

```mermaid
erDiagram
    agents ||--o{ agent_versions : has
    agents ||--o{ runs : owns
    agent_versions ||--o{ runs : produces
    runs ||--o{ spans : contains
    runs ||--o{ evaluations : evaluated_by
    runs ||--o{ alerts : triggers
    datasets ||--o{ dataset_cases : contains
    datasets ||--o{ evaluation_jobs : used_by
    agents ||--o{ evaluation_jobs : evaluated
    agent_versions ||--o{ evaluation_jobs : evaluated
    evaluation_jobs ||--o{ evaluation_case_results : contains
    dataset_cases ||--o{ evaluation_case_results : produces
    alert_rules ||--o{ alerts : triggers
    copilot_sessions ||--o{ copilot_messages : contains
    copilot_sessions ||--o{ copilot_actions : prepares
    reports }o--|| agents : scoped_to
```

## 表结构

### agents

保存已接入的 Agent。MVP 中 Agent 由 Trace 上报自动创建。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `name` | varchar | Agent 名称 |
| `agent_type` | enum | `rag` 或 `workflow` |
| `environment` | enum | `demo`、`staging`、`production` |
| `status` | varchar | `active`、`inactive`、`error` |
| `owner` | varchar nullable | 负责人 |
| `integration_type` | varchar | `sdk`、`langgraph_callback`、`middleware` |
| `last_seen_at` | timestamptz nullable | 最近 Trace 上报时间 |
| `metadata` | JSONB | 扩展信息 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

约束和索引：

- 唯一约束：`(name, agent_type, environment)`。
- 索引：`agent_type`、`environment`、`status`、`last_seen_at`。

### agent_versions

保存 Agent 的版本、模型和配置摘要。由上报接口根据版本信息自动创建或更新。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `agent_id` | FK | 关联 `agents.id` |
| `version` | varchar | 版本号，例如 `v1` |
| `model_name` | varchar nullable | 模型名称 |
| `prompt_hash` | varchar nullable | Prompt hash |
| `config` | JSONB | 参数、top_k、温度等配置摘要 |
| `is_active` | boolean | 是否为当前活跃版本 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

约束和索引：

- 唯一约束：`(agent_id, version, prompt_hash)`。
- 索引：`agent_id`、`version`、`is_active`。

### runs

保存一次完整的 RAG 或业务流程 Agent 执行。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `agent_id` | FK | 关联 `agents.id` |
| `agent_version_id` | FK nullable | 关联 `agent_versions.id` |
| `trace_id` | varchar | 外部 Trace ID |
| `source` | varchar | `demo`、`sdk`、`seed` |
| `user_input` | text | 用户问题或任务请求 |
| `input_summary` | varchar nullable | 列表用摘要 |
| `status` | enum | `success`、`warning`、`failed`、`pending` |
| `failure_reason` | varchar nullable | 主要失败原因 |
| `risk_level` | enum nullable | `low`、`medium`、`high` |
| `overall_score` | numeric nullable | 0-100 总分 |
| `started_at` | timestamptz | 开始时间 |
| `ended_at` | timestamptz nullable | 结束时间 |
| `latency_ms` | integer nullable | 总耗时 |
| `total_tokens` | integer nullable | 总 token |
| `estimated_cost` | numeric nullable | 成本估算 |
| `alert_count` | integer | 关联告警数量冗余字段 |
| `metadata` | JSONB | 请求上下文、业务对象等扩展信息 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

约束和索引：

- 唯一约束：`trace_id`。
- 索引：`agent_id, started_at`。
- 索引：`agent_version_id, started_at`。
- 索引：`status, started_at`。
- 索引：`risk_level, started_at`。
- 索引：`overall_score`。
- 索引：`failure_reason`。
- 搜索索引：`trace_id`、`user_input`、错误摘要可使用 trigram 或 full-text 后续扩展。

Dashboard 聚合主要使用：

- `status`
- `risk_level`
- `overall_score`
- `latency_ms`
- `estimated_cost`
- `started_at`
- `agent_id`
- `agent_version_id`

### spans

保存一次 Run 内的执行步骤。RAG 的检索、生成、引用校验，流程 Agent 的节点和工具调用都用 Span 表示。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `run_id` | FK | 关联 `runs.id` |
| `span_id` | varchar | 外部 Span ID |
| `parent_span_id` | varchar nullable | 父 Span ID |
| `span_type` | enum | Span 类型 |
| `name` | varchar | Span 名称 |
| `status` | enum | `success`、`warning`、`failed`、`pending` |
| `started_at` | timestamptz | 开始时间 |
| `ended_at` | timestamptz nullable | 结束时间 |
| `latency_ms` | integer nullable | 耗时 |
| `input_payload` | JSONB | 输入载荷 |
| `output_payload` | JSONB | 输出载荷 |
| `error_payload` | JSONB nullable | 错误信息 |
| `metadata` | JSONB | 扩展信息 |
| `created_at` | timestamptz | 创建时间 |

约束和索引：

- 唯一约束：`(run_id, span_id)`。
- 索引：`run_id, started_at`。
- 索引：`span_type`。
- 索引：`status`。
- JSONB GIN 索引可后续加在 `error_payload` 和 `metadata` 上。

### evaluations

保存 Run 级评测结果。Dataset 样本级结果放在 `evaluation_case_results`。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `run_id` | FK | 关联 `runs.id` |
| `evaluation_type` | varchar | `rag_run`、`workflow_run` |
| `status` | enum | `passed`、`warning`、`failed` |
| `score` | numeric | 总分 |
| `risk_level` | enum | 风险等级 |
| `metrics` | JSONB | 指标分数 |
| `judge_output` | JSONB | 模型裁判理由 |
| `suggestions` | JSONB | 优化建议 |
| `model_name` | varchar nullable | 评测模型 |
| `created_at` | timestamptz | 创建时间 |

约束和索引：

- 索引：`run_id`。
- 索引：`evaluation_type`。
- 索引：`score`。
- 索引：`risk_level`。
- 索引：`created_at`。

RAG `metrics` 示例：

```json
{
  "answer_relevance": 82,
  "groundedness": 45,
  "citation_coverage": 50,
  "hallucination_risk": 88
}
```

Workflow `metrics` 示例：

```json
{
  "task_completion": 90,
  "tool_correctness": 78,
  "step_order": 85,
  "risk_compliance": 60
}
```

### run_evidence

保存从 Run 和 Span 中提取出的证据视图，主要服务 Evidence Tab 和 Copilot 证据引用。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `run_id` | FK | 关联 `runs.id` |
| `evidence_type` | varchar | `retrieved_doc`、`citation_mapping`、`unsupported_claim` |
| `title` | varchar | 证据标题 |
| `summary` | text nullable | 证据摘要 |
| `payload` | JSONB | 文档片段、引用映射、无证据结论等 |
| `created_at` | timestamptz | 创建时间 |

索引：

- `run_id`
- `evidence_type`

说明：该表不是必须的原始数据表，而是为了前端 Evidence Tab 和 Copilot 查询更方便，避免每次都从 spans 的 JSONB 中临时解析。

### datasets

保存评测测试集。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `name` | varchar | 测试集名称 |
| `agent_type` | enum | `rag` 或 `workflow` |
| `description` | text nullable | 描述 |
| `case_count` | integer | 样本数冗余字段 |
| `metadata` | JSONB | 扩展信息 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

索引：

- `agent_type`
- `created_at`

### dataset_cases

保存测试集中的单条测试样本。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `dataset_id` | FK | 关联 `datasets.id` |
| `agent_type` | enum | `rag` 或 `workflow` |
| `input_payload` | JSONB | 用户问题或任务请求 |
| `expected_behavior` | text | 预期行为 |
| `evaluation_criteria` | JSONB | 重点评测标准 |
| `source_run_id` | FK nullable | 来源 Run |
| `tags` | text[] / JSONB | 标签 |
| `metadata` | JSONB | 错误回答、证据摘要、风险标签等 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

索引：

- `dataset_id`
- `agent_type`
- `source_run_id`
- `tags` 可后续加 GIN 索引。

### evaluation_jobs

保存 Dataset 级评测任务。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `name` | varchar | 任务名称 |
| `dataset_id` | FK | 关联 `datasets.id` |
| `agent_id` | FK | 关联 `agents.id` |
| `agent_version_id` | FK nullable | 关联 `agent_versions.id` |
| `status` | enum | `queued`、`running`、`completed`、`failed` |
| `trigger_type` | varchar | `manual`、`from_run`、`scheduled_reserved` |
| `pass_rate` | numeric nullable | 通过率 |
| `average_score` | numeric nullable | 平均分 |
| `failed_case_count` | integer | 失败样本数 |
| `risk_summary` | JSONB | 风险分布 |
| `summary` | JSONB | 任务摘要 |
| `error_message` | text nullable | 任务失败原因 |
| `created_at` | timestamptz | 创建时间 |
| `started_at` | timestamptz nullable | 开始时间 |
| `finished_at` | timestamptz nullable | 完成时间 |

索引：

- `dataset_id`
- `agent_id, created_at`
- `agent_version_id`
- `status`
- `created_at`

### evaluation_case_results

保存 Dataset 评测任务中的样本级结果。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `job_id` | FK | 关联 `evaluation_jobs.id` |
| `dataset_case_id` | FK | 关联 `dataset_cases.id` |
| `status` | enum | `passed`、`warning`、`failed` |
| `score` | numeric | 样本总分 |
| `risk_level` | enum | 风险等级 |
| `metrics` | JSONB | 样本指标 |
| `actual_output` | JSONB | 实际输出 |
| `judge_output` | JSONB | 裁判理由 |
| `suggestions` | JSONB | 优化建议 |
| `created_at` | timestamptz | 创建时间 |

索引：

- `job_id`
- `dataset_case_id`
- `status`
- `risk_level`
- `score`

### alerts

保存异常行为和风险事件。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `agent_id` | FK nullable | 关联 Agent |
| `run_id` | FK nullable | 关联 Run |
| `rule_id` | FK nullable | 关联 Alert Rule |
| `alert_type` | varchar | 告警类型 |
| `severity` | enum | `info`、`warning`、`critical` |
| `status` | enum | `open`、`acknowledged`、`resolved` |
| `title` | varchar | 标题 |
| `description` | text | 描述 |
| `evidence` | JSONB | 触发证据 |
| `suggested_actions` | JSONB | 建议动作 |
| `acknowledged_at` | timestamptz nullable | 确认时间 |
| `resolved_at` | timestamptz nullable | 解决时间 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

索引：

- `agent_id, created_at`
- `run_id`
- `rule_id`
- `status`
- `severity`
- `alert_type`
- `created_at`

### alert_rules

保存内置告警规则和用户可调整阈值。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `name` | varchar | 规则名称 |
| `rule_type` | varchar | `failure_rate`、`hallucination_risk` 等 |
| `agent_id` | FK nullable | 为空表示全局规则 |
| `enabled` | boolean | 是否启用 |
| `thresholds` | JSONB | 阈值配置 |
| `window_minutes` | integer | 统计窗口 |
| `severity` | enum | 默认严重级别 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

索引：

- `rule_type`
- `agent_id`
- `enabled`

内置规则类型：

- `failure_rate`
- `hallucination_risk`
- `tool_failure`
- `latency_spike`
- `cost_spike`
- `risk_compliance_failure`
- `missing_citation_rate`

### copilot_sessions

保存 Copilot 诊断会话。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `title` | varchar | 会话标题 |
| `scope` | JSONB | 当前诊断范围 |
| `created_at` | timestamptz | 创建时间 |
| `updated_at` | timestamptz | 更新时间 |

索引：

- `created_at`
- `updated_at`

### copilot_messages

保存 Copilot 消息。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `session_id` | FK | 关联 `copilot_sessions.id` |
| `role` | enum | `user`、`assistant`、`system` |
| `content` | text | 消息内容 |
| `scope` | JSONB | 发送该消息时的上下文 |
| `evidence_refs` | JSONB | 引用证据 |
| `action_refs` | JSONB | 关联动作 |
| `created_at` | timestamptz | 创建时间 |

索引：

- `session_id, created_at`
- `role`

### copilot_actions

保存 Copilot 准备的待确认动作。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `session_id` | FK | 关联会话 |
| `message_id` | FK nullable | 来源消息 |
| `action_type` | varchar | `create_evaluation_job`、`save_report`、`ack_alert` 等 |
| `status` | varchar | `pending`、`confirmed`、`cancelled`、`executed`、`failed` |
| `summary` | text | 操作摘要 |
| `payload` | JSONB | 动作参数 |
| `result_payload` | JSONB nullable | 执行结果 |
| `created_at` | timestamptz | 创建时间 |
| `confirmed_at` | timestamptz nullable | 确认时间 |
| `executed_at` | timestamptz nullable | 执行时间 |

索引：

- `session_id`
- `status`
- `action_type`
- `created_at`

### reports

保存生成的 Markdown 报告。

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | UUID / string | 主键 |
| `report_type` | enum | `evaluation`、`diagnosis`、`version_comparison` |
| `title` | varchar | 报告标题 |
| `scope` | JSONB | 报告范围 |
| `content_markdown` | text | Markdown 内容 |
| `agent_id` | FK nullable | 关联 Agent |
| `run_id` | FK nullable | 关联 Run |
| `evaluation_job_id` | FK nullable | 关联评测任务 |
| `created_by` | varchar | `copilot`、`worker`、`user` |
| `created_at` | timestamptz | 创建时间 |

索引：

- `report_type`
- `agent_id`
- `run_id`
- `evaluation_job_id`
- `created_at`

## 当前实现备注

Phase 1 已完成核心表结构和初始迁移。当前实现采用字符串枚举与 JSONB 证据载荷，优先保证查询清晰、迁移简单和 Demo 数据可复现。

Demo seed 使用稳定业务 ID 和 `demo` 来源字段写入数据，支持通过 `--reset-demo` 清理并重建 Demo 数据，不默认清空真实接入数据。

Phase 2 已基于 `runs`、`spans`、`run_evidence` 和 `evaluations` 实现读取查询，支撑运行列表、Trace Detail、Evidence Tab 和 Evaluation Tab 的第一版展示。

Phase 3 已基于 `agents`、`agent_versions`、`runs` 和 `spans` 实现 Trace Ingestion 第一版闭环。`POST /api/v1/ingest/traces` 会按 `agent_name + agent_type + environment` 复用 Agent，按 Agent、版本号和 `prompt_hash` 复用 Agent Version，按 `trace_id` 幂等更新 Run，并替换该 Run 下的 Spans。Python SDK 可通过手动埋点或 `AgentOpsLangGraphCallback` 上报数据；后者使用 `integration_type=langgraph_callback`，并生成 `workflow_node`、`tool_call` 和 `approval` Span。SDK 在生成 Span payload 时默认递归脱敏常见敏感字段，并截断超过 8192 字符的单个字符串；脱敏字段和截断阈值可通过客户端参数或环境变量配置，以降低敏感输入输出和超长上下文落库风险。SDK 验证脚本写入的数据使用 `source=sdk` 和独立 `environment`，不会被 Demo reset 清理。

Phase 4 评测与 Worker MVP 已开始写入真实派生数据。`extract_run_evidence` 使用稳定 `worker_evidence_*` ID 写入 Worker 派生 Evidence；重跑时只替换 Worker 派生证据，不删除 Demo 或人工证据。`evaluate_run` 使用稳定 `worker_eval_*` ID 写入规则版 Run Evaluation，并回写 `runs.overall_score` 和 `runs.risk_level`。`check_alert_rules` 使用稳定 `worker_alert_*` ID 写入告警，并回写 `runs.alert_count`，避免任务重试造成重复告警。`evaluate_dataset_job` 使用稳定 `worker_case_result_*` ID 写入样本级结果，并汇总 `evaluation_jobs.pass_rate`、`average_score`、`failed_case_count`、`risk_summary` 和 `summary`。

Phase 6 已基于既有 `agents`、`agent_versions`、`runs`、`alerts`、`alert_rules` 和 `reports` 表实现控制台读取与处理 API。Dashboard API 聚合运行指标、风险趋势、Agent 风险排行和最近异常；Agents API 汇总 Agent 健康、当前版本和版本列表；`alerts.status` 支持 `open`、`acknowledged`、`resolved`，并通过 `acknowledged_at`、`resolved_at` 记录处理时间；`alert_rules.thresholds`、`window_minutes`、`severity` 和 `enabled` 可通过 API 更新；`reports.content_markdown` 可通过详情接口读取，也可通过保存接口写入新的 Markdown 报告。

Phase 7 已复用 `copilot_sessions`、`copilot_messages` 和 `copilot_actions` 表实现 Copilot 全屏页。会话列表按 `updated_at` 与 `created_at` 倒序返回最近诊断会话，并聚合消息数、pending action 数和最后一条消息摘要；会话详情继续通过消息与 action 表提供 Evidence / Actions 面板数据。

## 关键查询支持

### Overview

主要依赖：

- `runs`
- `evaluations`
- `alerts`
- `agents`

关键索引：

- `runs(agent_id, started_at)`
- `runs(status, started_at)`
- `runs(risk_level, started_at)`
- `runs(agent_version_id, started_at)`
- `alerts(status, created_at)`
- `alerts(agent_id, created_at)`

### Runs 列表

主要依赖：

- `runs`
- `agents`
- `agent_versions`
- `alerts`

关键筛选：

- 时间范围。
- Agent。
- Agent 类型。
- 版本。
- 状态。
- 风险等级。
- 分数范围。
- 失败原因。
- 是否有关联告警。
- 用户输入 / Trace ID / 错误信息搜索。

### Trace Detail

主要依赖：

- `runs`
- `spans`
- `evaluations`
- `run_evidence`

关键索引：

- `spans(run_id, started_at)`
- `evaluations(run_id)`
- `run_evidence(run_id, evidence_type)`

### Evaluations

主要依赖：

- `datasets`
- `dataset_cases`
- `evaluation_jobs`
- `evaluation_case_results`

关键索引：

- `dataset_cases(dataset_id)`
- `evaluation_jobs(dataset_id)`
- `evaluation_jobs(agent_id, created_at)`
- `evaluation_case_results(job_id)`
- `evaluation_case_results(status)`
- `evaluation_case_results(risk_level)`

### Copilot

主要依赖：

- `copilot_sessions`
- `copilot_messages`
- `copilot_actions`
- 以及被 `scope` 引用的 Run、Evaluation、Alert、Report 等对象。

关键点：

- Copilot 不直接依赖向量库。
- 第一版通过结构化查询和 JSONB 证据引用生成上下文。
- Evidence 面板使用 `evidence_refs` 定位对象。
- 当前规则版 Run 诊断直接读取 `runs`、`run_evidence` 和 `evaluations`，返回诊断结果和 pending 建议动作，并写入 `copilot_sessions`、`copilot_messages` 与 `copilot_actions`，便于后续审计和会话回放。
- 当前“加入回归测试集”确认动作直接写入 `dataset_cases`，使用 `source_run_id` 与目标 `dataset_id` 做幂等判断；重复确认会复用既有样本，不会重复增加 `case_count`，并会将对应 `copilot_actions.status` 更新为 `executed`。

## 第一版暂不做

- 多租户组织表。
- 完整 RBAC 权限模型。
- OpenTelemetry 原生表结构。
- 完整事件溯源。
- Dataset 版本表。
- 评论和处理时间线表。
- 报告删除和归档状态。

这些能力可以后续在不推翻核心模型的基础上扩展。

## 当前实现备注（2026-05-17）

- `agents` 的真实身份口径为 `agent_name + agent_type + environment`。关闭演示功能时，查询层会过滤 Demo、测试、探针和 SDK 验证数据。
- `agent_versions` 记录业务 Agent 上报的 `agent_version`，并可结合 `model_name`、`prompt_hash` 和配置摘要表达模型、Prompt 或规则配置变更。
- `runs.overall_score` 和 `runs.risk_level` 由 Evaluation 流水线回写。缺少 Evaluation 时，前端应展示“未评估”，而不是把空值当作 0 分。
- `runs.total_tokens` 和 `runs.estimated_cost` 可由 Run 直接上报，也可从 Span metadata 汇总。成本字段统一表达美元估算值。
- Copilot 运行诊断依赖 `runs`、`spans`、`run_evidence` 和 `evaluations`；缺少评测记录时，诊断接口应返回可理解的降级信息。
