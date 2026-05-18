# AgentOps Copilot

AgentOps Copilot 是一个面向企业 AI Agent 的可观测、自动评测与智能诊断平台。它可以采集 RAG 助手和业务流程 Agent 的运行轨迹，评估每次运行质量，发现异常行为，并通过对话式 Copilot 给出诊断结论、证据说明和优化建议。

## 在线体验

- 控制台地址：[http://117.72.45.27:8090](http://117.72.45.27:8090)
- 健康检查：[http://117.72.45.27:8090/api/v1/health](http://117.72.45.27:8090/api/v1/health)
- 当前接入示例：云舟知识库助手（RAG）与企业采购申请与审批 Agent（Workflow）。

说明：在线环境用于展示 AgentOps Copilot 的运行追踪、自动评测、告警治理和诊断助手能力。演示功能打开时可同时查看 Demo 数据与真实接入数据；关闭时只展示真实接入 Agent。

## 核心能力

- **Trace 采集**：记录 LLM 调用、检索步骤、工具调用、LangGraph 节点、错误、延迟和成本。
- **自动评测**：评估 RAG 回答质量、流程执行正确性、工具调用合理性、风险合规性和任务完成度。
- **智能诊断**：通过 Copilot 分析异常运行、总结评测结果、生成优化建议和 Markdown 报告。
- **运维看板**：展示运行历史、成功率、失败分类、模型成本、响应延迟、风险事件和 Agent 版本对比。

## 目标接入项目

- **企业知识库 RAG 助手**：Next.js、FastAPI、PostgreSQL、pgvector、DashScope Embedding、DeepSeek Chat。
- **企业业务流程 Agent**：Next.js、FastAPI、PostgreSQL、LangGraph、OpenAI-compatible Chat Completions、JSON mode。

## 项目状态

当前项目已完成第一版 MVP：Phase 0 至 Phase 7 均已落地，具备 Docker Compose 一键启动、Demo 数据、运行轨迹、Trace Ingestion、Python SDK、评测 Worker、Copilot 诊断闭环、总览 / Agent 管理 / 运行追踪 / 评测中心 / 告警中心 / 诊断助手控制台页面，以及面向开源使用者的中文文档。

已完成能力包括：

- 工程骨架、Docker Compose 基础设施、后端健康检查和 Nginx 统一入口。
- 核心数据模型、Alembic 初始迁移和幂等 Demo seed 脚本。
- 第一条 RAG 幻觉风险核心案例，以及支撑 Overview、Runs、Evaluations、Alerts、Reports 的 Demo 数据。
- Runs / Trace 读取 API 与运行追踪页面，可查询运行列表、打开运行详情、切换运行轨迹 / 证据与引用 / 评测结果 / 原始数据，并查看步骤详情。
- 当前运行 Copilot 诊断接口与运行追踪右侧诊断助手面板，可基于运行、Span、证据引用和评测结果返回中文结构化诊断，记录会话消息和建议动作，并确认写入回归测试样本。
- Trace Ingestion 第一段接口，可通过固定 API Key 接收外部 Run + Spans，并自动创建或复用 Agent / Version。
- Python SDK 第一版接入能力，可用 `AgentOpsClient.from_env()`、`AgentOpsClient.trace()`、`trace.span()` 和 `AgentOpsLangGraphCallback` 采集 RAG / Workflow Agent 运行，并可配置常见敏感字段脱敏和超长字符串截断。
- Phase 4 评测闭环，可在 Trace 上报后触发 `run_evaluation_pipeline`，默认使用规则评测，也可通过 `EVALUATOR_MODE=model_real` 接入真实 DeepSeek 评测模型；Dataset 评测任务完成后，Worker 会自动写入样本级结果、任务汇总和一份可下载的 Markdown 评测报告。
- Phase 6 控制台闭环，提供 Dashboard、Agents、Alerts、Alert Rules 和 Reports API，并将 `/overview`、`/agents`、`/alerts` 和报告区域升级为真实数据页面。
- Phase 7 成品化收尾，提供 `/copilot` 全屏诊断工作区、中文化工作台导航、全局演示功能开关、总览指标悬停说明、风险趋势进度条口径说明与百分比标签、待处理事项优先级标识、可拖拽诊断助手侧栏、按页面变化的局部连续对话体验、部署指南、SDK 接入指南、Demo 演示脚本和页面级验证脚本。
- 真实接入视图会过滤 Demo、历史测试、探针和 Phase/WorkerDataset 测试评测数据，避免评测中心、报告区和 Agent 页面混入非真实业务记录。

已完成的设计文档：

- [产品需求文档](docs/prd.md)
- [产品说明](docs/product-brief.md)
- [技术架构](docs/architecture.md)
- [数据模型](docs/data-model.md)
- [开发里程碑](docs/roadmap.md)
- [部署指南](docs/deployment-guide.md)
- [SDK 接入指南](docs/sdk-integration-guide.md)
- [真实 Agent 接入协调指南](docs/real-agent-integration-guide.md)
- [Demo 演示脚本](docs/demo-script.md)

已创建的工程骨架：

- `frontend/`：Next.js 14、React、TypeScript、Tailwind CSS 控制台骨架。
- `backend/`：FastAPI、Alembic、Celery Worker 后端骨架。
- `sdk/`：Python SDK 包结构。
- `infra/`：Nginx 反向代理配置。
- `scripts/`：Demo 数据初始化脚本入口。
- `docker-compose.yml`：本地与演示环境一键启动编排。

已创建的核心数据能力：

- SQLAlchemy 核心模型。
- Alembic 初始迁移。
- 幂等 Demo seed 脚本。
- 第一条 RAG 幻觉风险核心案例。

已实现的 Phase 2 读取接口：

```text
GET /api/v1/runs
GET /api/v1/runs/{run_id}
GET /api/v1/runs/{run_id}/spans
GET /api/v1/runs/{run_id}/evidence
GET /api/v1/runs/{run_id}/evaluation
```

已实现的 Phase 5 首段诊断接口：

```text
POST /api/v1/copilot/run-diagnosis
GET  /api/v1/copilot/sessions
GET  /api/v1/copilot/sessions/{session_id}/messages
POST /api/v1/copilot/sessions/{session_id}/messages:stream
POST /api/v1/copilot/actions/add-to-regression-dataset:confirm
```

已实现的 Phase 3 首段写入接口：

```text
POST /api/v1/ingest/traces
```

该接口使用 `X-AgentOps-Api-Key` 认证，按 `trace_id` 幂等写入 Run，并替换该 Run 下的 Spans。首次上报会自动创建 Agent 和 Agent Version；重复上报同一 `trace_id` 会更新 Run 与 Spans，避免重复数据。

已实现的 Phase 3 SDK 能力：

- `AgentOpsClient.from_env()`：从 `AGENTOPS_ENDPOINT`、`AGENTOPS_API_KEY`、`AGENTOPS_AGENT_NAME`、`AGENTOPS_AGENT_TYPE` 等环境变量初始化 SDK。
- `AgentOpsClient.trace()`：记录一次用户请求并在上下文退出时上报。
- `trace.span()`：记录检索、生成、工具调用等步骤的输入、输出、耗时、状态和异常。
- `AgentOpsLangGraphCallback`：记录 Workflow Agent 的 `workflow_node`、`tool_call` 和 `approval` Span。
- Span 输入输出默认递归脱敏 `password`、`token`、`api_key`、`secret`、`authorization`，并支持通过 `redact_keys` 或 `AGENTOPS_REDACT_KEYS` 配置。
- Span 输入输出中的单个字符串超过 8192 字符时默认截断，并支持通过 `max_string_length` 或 `AGENTOPS_MAX_STRING_LENGTH` 配置。
- `scripts/verify_sdk_ingest.py`：使用本仓库 SDK 发起测试 Trace，并通过 Runs API 查询确认写入结果；可选 `from_env` 模式会覆盖环境变量初始化、脱敏和截断验证。

已实现的 Phase 4 评测与 Worker 能力：

- `run_evaluation_pipeline(run_id)`：串联 Evidence 提取、Run 级评测和告警检查。
- `extract_run_evidence(run_id)`：从 retrieval / generation Span 中提取检索证据和无证据结论。
- `evaluate_run(run_id)`：默认使用规则版评测器生成 `evaluations`，也可在 `EVALUATOR_MODE=model_real` 时调用真实 DeepSeek 评测模型，并回写 `runs.overall_score` 与 `runs.risk_level`。
- `check_alert_rules(agent_id, run_id)`：根据启用的告警规则生成 `alerts`，并回写 `runs.alert_count`。
- `POST /api/v1/ingest/traces` 成功落库后会触发 Worker pipeline 入队；入队失败不会影响 Trace 写入结果。
- Dataset API：支持创建、列表、详情、样本列表、手动添加样本，以及从 Run 生成 Dataset Case。
- Evaluation Job API：支持创建任务、列表、详情和样本级结果分页查询。
- `evaluate_dataset_job(job_id)`：执行规则版 Dataset 回归评测，写入 `evaluation_case_results`，汇总 `pass_rate`、`average_score`、`failed_case_count` 和风险分布，并幂等生成 `created_by=worker` 的 Markdown 评测报告。
- 前端 `/evaluations` 页面：展示数据集、样本库、评测任务、样本级结果和报告；页面内可直接创建数据集、手动添加样本、从 Run 自动沉淀样本、创建评测任务，并在创建任务时明确展示当前使用的数据集、目标 Agent 和版本。报告区域会提示 Worker 自动生成报告，也支持按当前评测任务一键重新生成 Markdown 报告并下载。

已实现的 Phase 6 控制台能力：

```text
GET   /api/v1/dashboard/overview
GET   /api/v1/agents
GET   /api/v1/agents/{agent_id}
GET   /api/v1/agents/{agent_id}/versions
GET   /api/v1/agents/{agent_id}/health
GET   /api/v1/alerts
GET   /api/v1/alerts/{alert_id}
PATCH /api/v1/alerts/{alert_id}
GET   /api/v1/alert-rules
PATCH /api/v1/alert-rules/{rule_id}
GET   /api/v1/reports
GET   /api/v1/reports/{report_id}
POST  /api/v1/reports
```

- Dashboard API：返回 8 个核心指标、风险趋势、Agent 风险排行和最近异常。
- Agents API：返回 Agent 列表、详情、版本和健康摘要。
- Alerts API：支持按状态和严重级别查询，返回关联 Agent、Run 和规则摘要。
- Alert Rules API：支持查看规则，并调整启用状态、阈值、时间窗口和默认严重级别。
- Reports API：支持报告列表、Markdown 报告详情读取和报告保存。
- 前端工作台：左侧提供“打开演示功能 / 关闭演示功能”开关，关闭时只展示真实接入 Agent、运行和配置入口；打开时展示 Demo 数据，并同时保留真实接入 Agent。
- 前端 `/overview` 页面：展示核心指标、风险趋势、Agent 风险排行和最近异常；指标、趋势和排行支持悬停查看含义，指标区和主体分栏会随可用宽度自适应重排；风险趋势进度条按“当前风险等级运行次数 / 最高分组运行次数”归一化展示，并单独显示次数占比、百分比和平均分；最近异常可区分“需要处理”和“仅供观察”，并跳转到对应运行或告警处理页面。
- 前端 `/agents` 页面：展示 Agent 健康矩阵、接入状态、当前版本、版本列表和健康摘要。
- 前端 `/alerts` 页面：展示告警处理队列、规则阈值、处理摘要和关联报告。
- 前端 Reports 区域：在 `/evaluations` 中展示评测、异常诊断和版本对比 Markdown 报告。
- 前端 `/copilot` 页面：展示会话列表、提示词库、对话区、证据与动作面板和安全边界说明；右侧常驻诊断助手支持清空当前对话、Enter 发送、自动滚动到底部，并根据总览、评测、告警和诊断工作区提供不同快捷问题。

当前验证状态：

- 后端健康检查、Demo seed 集成测试、Runs API、Trace Ingestion API、SDK 验证脚本和 Copilot Run 诊断 / 确认动作 API 测试通过。
- 前端 `/runs` 页面本机构建通过，并已完成 Docker 镜像级验证和浏览器截图检查。
- `verify:runs` 可验证核心 RAG 幻觉风险演示链路：上海差旅问题、6 个 Span、证据中的 650 元无证据结论、评测中的 62 / high / hallucination_risk 88、Copilot 会话消息、SSE 事件、pending/action executed 状态流转，以及“加入回归测试集”确认写入结果。
- `verify:evaluations` 可验证评测中心页面、Datasets API、Dataset Cases API、Evaluation Jobs API 和样本级结果 API。
- `verify:alerts` 可验证告警中心页面、Alerts API、Alert Rules API、Reports API 和告警确认状态流转。
- `verify:overview`、`verify:agents`、`verify:reports` 和 `verify:copilot` 可验证总览、Agent 管理、报告和诊断助手全屏页演示链路。
- `verify:demo-mode` 可验证关闭演示时隐藏 Demo Agent、历史测试 Agent、探针运行和 Phase/WorkerDataset 测试评测数据，打开演示时 Demo 与真实接入 Agent 同时展示，以及 API 的 `include_demo=false` 过滤口径。
- Copilot 后端已拆分 `context_builder`、`rule_diagnoser`、`model_diagnoser` 和 `orchestrator`，并支持在 `rule`、`model_fake` 与 `model_real` 三种诊断器之间切换；`model_fake` 已经过 prompt payload、fake client 和结构化结果校验链路，`model_real` 已接入 DeepSeek/OpenAI-compatible Chat Completions 客户端、超时、错误分类和手动验证脚本。
- SDK 第一版已支持手动埋点、LangGraph callback 第一段、环境变量初始化、Span 输入输出记录、可配置敏感字段脱敏、可配置超长字符串截断、异常状态标记和失败不影响业务主流程的同步上报。
- Phase 4 已支持 Trace 上报后的 Run 级规则评测、可选真实 DeepSeek Run 级模型评测、Dataset 回归评测、样本级结果查询和 Evaluations 页面；默认演示链路仍保持规则评测以避免外部模型依赖。

## 本地启动

复制环境变量模板：

```bash
cp .env.example .env
```

启动基础服务：

```bash
docker compose up -d
```

健康检查：

```bash
curl http://localhost/health
curl http://localhost/api/v1/health
```

验证 Runs / Trace 核心演示链路：

```bash
cd frontend
npm run verify:runs
```

验证 Evaluations / Dataset 核心演示链路：

```bash
cd frontend
npm run verify:evaluations
```

验证 Overview / Agents / Alerts / Reports / Copilot 页面：

```bash
cd frontend
npm run verify:overview
npm run verify:agents
npm run verify:alerts
npm run verify:reports
npm run verify:copilot
npm run verify:demo-mode
```

验证 SDK 到 Ingestion API 的写入链路：

```bash
python scripts/verify_sdk_ingest.py
```

如需验证 SDK `from_env()` 初始化、可配置脱敏和可配置截断，可显式提供 SDK 环境变量：

```bash
AGENTOPS_VERIFY_USE_FROM_ENV=true \
AGENTOPS_ENDPOINT=http://localhost/api/v1/ingest/traces \
AGENTOPS_API_KEY=change-me \
AGENTOPS_AGENT_NAME="SDK 验证 RAG 助手" \
AGENTOPS_AGENT_TYPE=rag \
AGENTOPS_REDACT_KEYS=password,token,api_key,secret,authorization,customer_id \
AGENTOPS_MAX_STRING_LENGTH=4096 \
python scripts/verify_sdk_ingest.py
```

如果在 backend 容器内运行该脚本，需要显式指定容器内 API 端口：

```bash
AGENTOPS_VERIFY_API_BASE_URL=http://127.0.0.1:8000/api/v1 python scripts/verify_sdk_ingest.py
```

默认 Compose 只暴露 Nginx 的 `80` 端口。PostgreSQL 和 Redis 仅在内部网络中访问。

部署或演示前请修改 `.env` 中的 `AGENTOPS_API_KEY`、`ADMIN_PASSWORD` 和数据库密码。

## 可选真实模型诊断验证

默认 Copilot 诊断器仍为 `rule`，前端演示和 `verify:runs` 不依赖外部模型。需要手动验证真实模型路径时，可在后端运行环境配置 OpenAI-compatible Chat Completions 参数：

```bash
MODEL_API_BASE=https://api.deepseek.com
MODEL_API_KEY=your-model-api-key
EVALUATOR_MODE=model_real
EVALUATOR_MODEL=deepseek-v4-flash
COPILOT_MODEL=deepseek-v4-flash
```

重启后端后，可以直接调用 API：

```bash
curl -X POST http://localhost/api/v1/copilot/run-diagnosis \
  -H "Content-Type: application/json" \
  -d '{"run_id":"demo_run_rag_shanghai_travel_hallucination","diagnoser":"model_real"}'
```

也可以运行开发辅助脚本，脚本会输出诊断结论、证据引用数量和建议动作状态：

```bash
python scripts/verify_copilot_model_real.py
```

验证真实 DeepSeek Run 级评测模型：

```bash
python scripts/verify_deepseek_evaluator.py
```

如果未配置 `MODEL_API_KEY`，脚本会给出明确中文提示并退出，不会发起 API 请求。`model_real` 缺少密钥、认证失败、限流、超时或非法 JSON 输出时，Copilot 诊断接口返回 `503`，并且不会写入伪造的 Copilot 会话、消息或 action；评测 Worker 在显式启用 `EVALUATOR_MODE=model_real` 后会使用真实 DeepSeek 结果写入 Evaluation。

## 初始化 Demo 数据

执行初始迁移和服务启动后，可以写入 Demo 数据：

```bash
docker compose exec backend python scripts/seed_demo_data.py --reset-demo
```

脚本会创建 RAG 助手、业务流程 Agent、版本、Runs、Trace Spans、Evidence、Evaluation、Alerts、Datasets、Evaluation Jobs 和 Reports。

核心 Demo 案例是“上海差旅住宿报销金额幻觉”：回答编造“650 元/天”，但检索证据没有支持该金额。

## 已知限制

- SDK 批量缓冲、整包大小限制、真实模型 Copilot 的前端切换和生产化接入仍在后续阶段实现。
- 当前 Copilot 默认诊断仍为规则版，不调用真实模型；`model_real` 已提供 API 开关和手动验证入口，但前端暂不暴露切换控件。诊断成功后会写入 `copilot_sessions`、`copilot_messages` 和 `copilot_actions`，并提供基于已生成诊断内容的 SSE 流式输出骨架。
- Docker Compose 环境依赖 Docker Hub 镜像拉取，网络不稳定时可能需要重试前端镜像构建。

## 最新真实接入口径（2026-05-17）

- 真实接入视图已稳定区分 Demo / Test / Probe 与真实 Agent。关闭演示功能时，Agent 管理、总览和运行追踪只统计真实接入数据；打开演示功能时，Demo 与真实 Agent 同时展示。
- 当前确认的真实 Agent 为 `Enterprise RAG Assistant`（`rag / dev / http / v1`）和 `企业采购申请与审批 Agent`（`workflow / dev / http / v1`）。
- 平均分来自 Worker 生成的 Evaluation。没有 Evaluation 时页面显示“未评估”，Run 轨迹、Span、Token 和成本仍可查看，但运行诊断报告需要等评测结果生成后才能产出。
- Agent 版本来自 Trace 上报的 `agent_version`，结合 `prompt_hash` 区分同一 Agent 的模型、Prompt 或配置版本；业务 Agent 升级后应随 Trace 上报新的版本。
- `/overview` 和 `/agents` 中高风险为 0 的 Agent 使用“无高风险运行”的中性表达，不再用绿色 `高风险 0`，避免把“无风险项”误解为一个绿色风险标签。
- Copilot 规则诊断器已按 Agent 类型区分诊断口径：RAG 关注 retrieval、citation 和 evidence，Workflow 关注 workflow_node、tool_call、approval 和 checkpoint。
- 告警中心中的“待处理告警”表示 `status=open` 的处理事项，“紧急告警”表示 `severity=critical` 的事项，“启用规则”表示当前正在运行的告警规则。告警不是高风险本身，而是由高风险、失败率、延迟、成本或引用缺失等规则条件触发的治理队列。
- 告警规则在 `/alerts` 页面下方“规则阈值”区域查看；当前后端可通过 `PATCH /api/v1/alert-rules/{rule_id}` 调整 `enabled`、`thresholds`、`window_minutes` 和 `severity`。真实接入视图中“启用规则”为 0 表示当前筛选范围没有正在生效的规则，并不表示高风险检测失效。
- 诊断助手工作区中的会话是历史诊断会话，可点击切换；提示词库是可复用问题模板；证据与动作面板记录助手回答引用的依据和需要人工确认的操作。
- 诊断助手的系统问答不只复述指标，会按 Agent 管理员视角解释风险水平、数据占比、是否需要立刻处理，以及下一步应查看的页面和处理动作。
