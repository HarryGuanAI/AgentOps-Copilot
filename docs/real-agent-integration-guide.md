# 真实 Agent 接入协调指南

本文档用于统一两个外部 Agent 项目接入 AgentOps Copilot 的字段口径、Span 规范和验证方式。接入过程应遵循“小步验证、上报失败不影响主业务”的原则：先接入一条真实业务请求，再补齐关键 Span 和页面验证。

## 接入对象

| Agent | agent_type | environment | agent_version | integration_type | 推荐入口 |
|---|---|---|---|---|---|
| Enterprise RAG Assistant | rag | dev | v1 | http | 业务侧轻量 HTTP Trace 客户端或 Python SDK |
| 企业采购申请与审批 Agent | workflow | dev | v1 | http | 业务侧轻量 HTTP Trace 客户端或 LangGraph callback |

统一字段基线：

- Enterprise RAG Assistant 使用 `agent_type: rag`、`environment: dev`、`agent_version: v1`。
- 企业采购申请与审批 Agent 使用 `agent_type: workflow`、`environment: dev`、`agent_version: v1`。

两个项目统一使用以下环境变量：

```bash
AGENTOPS_ENDPOINT=http://localhost/api/v1/ingest/traces
AGENTOPS_API_KEY=change-me
AGENTOPS_AGENT_NAME="Enterprise RAG Assistant"
AGENTOPS_AGENT_TYPE=rag
AGENTOPS_AGENT_VERSION=v1
AGENTOPS_ENVIRONMENT=dev
```

如果业务服务运行在 Docker 容器中，`localhost` 指向容器自身，应改为：

```bash
AGENTOPS_ENDPOINT=http://host.docker.internal/api/v1/ingest/traces
```

## 上报入口

外部 Agent 可以直接调用 Ingestion API，也可以使用 Python SDK。

HTTP 方式：

```text
POST /api/v1/ingest/traces
X-AgentOps-Api-Key: <AGENTOPS_API_KEY>
Content-Type: application/json
```

SDK 方式：

```python
from agentops_client import AgentOpsClient

client = AgentOpsClient.from_env()
```

无论使用哪种方式，每次用户请求应对应一个 `trace_id` 和一个 Run；同一个 `trace_id` 重复上报时，平台会幂等更新该 Run 并替换其 Spans。

## Run 字段规范

每条 Run 至少包含：

- `trace_id`：一次业务请求的稳定追踪 ID。
- `agent_name`：`Enterprise RAG Assistant` 或 `企业采购申请与审批 Agent`。
- `agent_type`：`rag` 或 `workflow`。
- `agent_version: v1`。
- `environment: dev`。
- `integration_type`：当前真实接入项目统一使用 `http`；若直接使用 SDK 可使用 `sdk`，LangGraph callback 可使用 `langgraph_callback`。
- `model_name`：实际调用模型名称，例如 `deepseek-chat` 或 OpenAI-compatible 模型名。
- `user_input`：用户输入摘要，避免写入完整敏感材料。
- `status`：`success`、`warning` 或 `failed`。
- `failure_reason`：失败时写入错误类型和摘要。
- `started_at`、`ended_at`、`latency_ms`。
- `total_tokens`、`estimated_cost`：可获得时填写；不可获得时留空。
- `metadata`：业务 ID、租户、会话、请求来源、版本补充信息等。

`metadata` 不应包含真实密钥、访问令牌、Cookie、Authorization 头或完整大段原始文档。

## Span 字段规范

每个 Span 至少包含：

- `span_id`：Span 唯一 ID。
- `parent_span_id`：可选，用于表达父子步骤。
- `span_type`：按下方类型规范填写。
- `name`：稳定、可读的步骤名称。
- `status`：`success`、`warning` 或 `failed`。
- `started_at`、`ended_at`、`latency_ms`。
- `input_payload`：输入摘要。
- `output_payload`：输出摘要。
- `error_payload`：失败时记录错误类型和错误摘要。
- `metadata`：业务上下文、token、estimated_cost、重试次数、供应商、审批结果等补充信息。

所有项目都应对 `password`、`token`、`api_key`、`secret`、`authorization`、`cookie` 等敏感字段脱敏，并截断超长字符串。

## RAG Agent Span 规范

Enterprise RAG Assistant 至少上报：

- `request`：用户问题、会话 ID、知识库范围摘要。
- `embedding`：查询 embedding 模型、维度、耗时和失败信息。
- `retrieval`：pgvector / hybrid search 的查询摘要、top_k、命中文档摘要、score、document_id、chunk_id。
- `generation`：模型名称、回答摘要、token、estimated_cost、流式完成状态。

建议补充：

- `rerank`：重排模型和候选数量。
- `citation_check`：citation 覆盖率、缺失引用、unsupported claims。
- `evidence`：可引用证据摘要、document_id、chunk_id、citation 映射。
- `error`：严格拒答、外部模型失败、知识库不可用等异常路径。

RAG 输出中可以记录 evidence/citation 的结构化摘要，但不要上报完整原始文档正文。

## Workflow Agent Span 规范

企业采购申请与审批 Agent 至少上报：

- `request`：采购申请自然语言输入、request_id、用户角色摘要。
- `workflow_node`：LangGraph 节点，例如 `parse_intent`、`plan_execution`、`wait_for_human`、`create_or_load_draft`。
- `tool_call`：预算校验、供应商查询、历史价格估算、采购规则检查等外部工具调用。
- `approval`：申请人确认、审批人决策、checkpoint 通过或拒绝。
- `generation`：最终响应或下一步指引。

建议在 `metadata` 中记录审批 checkpoint、业务对象 ID、规则版本、重试次数和人工介入状态。工具调用失败时应记录 `error_payload`，但不得阻断主业务的原有异常处理路径。

## 验证清单

每个项目完成接入后，按以下顺序验证：

1. AgentOps Copilot 健康检查：`GET http://localhost/api/v1/health`。
2. 业务项目健康检查，确认原业务入口仍可用。
3. 发起一条真实业务请求，记录返回的业务 ID 和 AgentOps `run_id`。
4. 查询 `GET http://localhost/api/v1/runs/{run_id}`，确认 Agent 元数据、版本、环境和状态正确。
5. 查询 `GET http://localhost/api/v1/runs/{run_id}/spans`，确认关键 Span 类型完整。
6. 打开 `/runs?run_id=<run_id>`，确认 Run 详情和 Span 时间线正常。
7. 打开 `/agents` 并关闭演示功能，确认只显示两个真实 Agent。
8. 打开 `/overview` 并关闭演示功能，确认指标只统计真实接入数据。
9. 打开演示功能，确认 Demo 和真实 Agent 同时展示。
10. 临时停止或隔离 AgentOps，确认 AgentOps 不可用时业务仍正常返回，日志只记录上报失败。

## 协作提示词基线

给外部项目接入窗口的提示词应包含：

- 项目路径、AgentOps Copilot 路径、AgentOps 本地地址和 Docker endpoint 写法。
- Agent 名称、`agent_type`、`environment`、`agent_version`、`integration_type`。
- 真实业务入口、核心执行链路、关键人工确认或审批入口。
- 必须上报的 Run 字段和 Span 字段。
- RAG 项目的 retrieval、generation、evidence/citation 要求。
- Workflow 项目的 workflow_node、tool_call、approval/checkpoint 要求。
- 敏感字段脱敏、超长字段截断、上报失败不影响业务的安全要求。
- 页面验证目标：`/agents`、`/runs`、`/overview`、演示功能开关。

公开文档和代码注释应保持中文、专业、开源口吻，不写入私有背景信息或真实密钥。

## 跨项目文档维护规则

三个项目的公开文档应保持同一套接入口径：

- AgentOps Copilot：维护统一指南、SDK / Ingestion API、评测与诊断机制、真实接入视图和页面验证方式。
- Enterprise RAG Assistant：维护本项目视角的 `docs/agentops-copilot-integration.md`，说明 RAG 链路、Span、Token / 成本、Docker endpoint 和业务验证方式。
- 企业采购申请与审批 Agent：维护本项目视角的 `docs/agentops-copilot-integration.md`，说明 Workflow 节点、工具调用、审批 checkpoint、Token / 成本和业务验证方式。

当任一项目修改以下内容时，需要同步检查另外两个项目的相关文档：

- 环境变量名称、默认 endpoint 或 Docker 网络写法。
- `agent_name`、`agent_type`、`agent_version`、`environment` 和 `integration_type`。
- Run / Span 字段、Span 类型和 token / estimated_cost 汇总规则。
- Evaluation、Evidence、告警和诊断助手的展示口径。
- `/agents`、`/runs`、`/overview`、`/evaluations` 的真实接入验证步骤。

私人进度、复盘和交接提示词只写入各项目被 `.gitignore` 忽略的本地笔记目录或规划文件：

- AgentOps Copilot：`task_plan.md`、`findings.md`、`progress.md`、`.private/`。
- Enterprise RAG Assistant：`private_notes/`。
- 企业采购申请与审批 Agent：`task_plan.md`、`findings.md`、`progress.md`、`private_notes/`。

公开文档不得包含真实密钥、真实账号密码、个人背景材料、个人复盘或仅面向本地演示的敏感说明。需要给后续窗口的接手提示词，应优先写入私人笔记；公开文档只保留可复用、专业、开源口吻的技术说明。

## 评测、诊断和版本口径

- Evaluation 是平均分、风险等级和运行诊断报告的基础数据。Trace 上报成功后，Worker 会异步执行 `run_evaluation_pipeline`，提取 Evidence、生成 Evaluation 并检查告警规则。
- 如果 Run 已落库但暂时没有 Evaluation，页面应显示“未评估”。这不代表 Trace 接入失败，只表示评测尚未生成或历史 Run 尚未补评。
- Copilot 的运行诊断报告依赖 Run、Span、Evidence 和 Evaluation。缺少 Evaluation 时，诊断接口会给出友好降级；右侧诊断助手仍可围绕当前页面指标、Agent、运行和告警进行自由问答。
- 诊断助手回答系统状态、风险水平和规则位置时，应采用 Agent 管理员口吻：先说明指标含义和当前占比，再判断是否需要处理，最后给出可执行入口，例如运行追踪、高风险筛选、告警中心规则阈值和回归测试集。
- RAG Agent 的评测重点是检索命中、引用覆盖、无证据结论和生成质量；Workflow Agent 的评测重点是流程节点、工具调用、规则校验、审批 checkpoint 和人工确认链路。
- `agent_version` 由业务 Agent 上报，表示业务侧 Agent、模型、Prompt 或关键配置的发布版本。平台不会主动替业务 Agent 升级版本，只会按上报内容创建或复用 Agent Version。
- `prompt_hash` 可用于区分同一 `agent_version` 下的 Prompt 或配置变体。生产环境建议在 Prompt、工具配置、规则版本或模型配置变更后同步更新 `agent_version` 或 `prompt_hash`。
- Token 和成本优先由业务 Agent 上报。若业务侧只能拿到分步骤 token，可放入 Span 的 `metadata`；平台会在 Run 级指标中汇总可识别的 token 和 estimated_cost。

## 告警规则口径

- 告警不是高风险本身。高风险来自 Evaluation 的 `risk_level=high`；告警是规则命中后生成的待处理事项。
- `待处理告警` 表示 `status=open`，`紧急告警` 表示 `severity=critical`，`启用规则` 表示当前真实视图中正在参与检测的告警规则。
- 告警规则在 AgentOps Copilot `/alerts` 页面下方“规则阈值”区域查看。当前后端修改入口为 `PATCH /api/v1/alert-rules/{rule_id}`，可调整 `enabled`、`thresholds`、`window_minutes` 和 `severity`。
- 真实接入视图会过滤 Demo、历史测试、探针和 Phase/WorkerDataset 测试规则。如果真实视图中启用规则为 0，表示当前筛选范围暂无生效规则，不表示 Trace、Evaluation 或高风险检测失效。
- 后续补可视化规则编辑入口前，公开文档应明确页面负责查看与解释，规则修改由 Alert Rules API 完成。

## 当前真实接入状态（2026-05-17）

| Agent | 类型 | 环境 | 版本 | 接入方式 | 当前验证状态 |
|---|---|---|---|---|---|
| Enterprise RAG Assistant | rag | dev | v1 | http | 已完成真实请求、Span、Token、成本、Evaluation 和页面验证 |
| 企业采购申请与审批 Agent | workflow | dev | v1 | http | 已完成真实请求、Span、审批 Span、Token、成本、Evaluation 和页面验证 |

截至本次维护，真实接入视图关闭演示功能后只显示上述两个 Agent。后续新增 Agent 时，应先保证最小真实请求可追踪，再补齐评测、告警和诊断报告。
