# 开发里程碑

## 目标

本路线图用于指导 AgentOps Copilot 从项目骨架到可演示 MVP 的开发过程。规划采用垂直切片优先的方式，每个阶段都应产出可运行、可验证、可展示的功能。

## 开发原则

- 先打通端到端主链路，再扩展页面和细节。
- 每个阶段必须有明确验收标准。
- Demo 数据和 E2E 验证要尽早进入项目。
- 优先保证企业落地感：稳定部署、清晰日志、状态可追踪、失败可解释。
- 不为了炫技引入过重架构。

## Phase 0：项目骨架与基础设施

目标：建立可运行的工程骨架。

当前状态：已完成。基础目录、Docker Compose、FastAPI、Celery Worker、Next.js、PostgreSQL、Redis 和 Nginx 已建立，健康检查链路可用。

交付物：

- `frontend/` Next.js 项目骨架。
- `backend/` FastAPI 项目骨架。
- `sdk/` Python SDK 目录骨架。
- `infra/` Nginx 配置骨架。
- `scripts/` 初始化和 Demo 数据脚本目录。
- `docker-compose.yml`。
- `.env.example`。
- 后端健康检查接口。
- PostgreSQL、Redis、Backend、Frontend、Worker、Nginx 可启动。

验收标准：

- `docker compose up -d` 可以启动基础服务。
- `GET /api/v1/health` 返回 ok。
- Nginx 能访问前端和 API。
- Alembic 能执行空迁移或初始迁移。

演示价值：

- 证明项目不是文档草案，而是可运行产品骨架。

## Phase 1：数据模型、迁移与 Demo Seed

目标：建立核心数据库模型和第一批 Demo 数据。

当前状态：已完成。核心 SQLAlchemy 模型、Alembic 初始迁移和 Demo seed 脚本已落地。Demo 数据包含 RAG 与 Workflow 两类 Agent、版本、Runs、Spans、Evidence、Evaluations、Alerts、Datasets、Evaluation Jobs 和 Reports。

交付物：

- SQLAlchemy 模型。
- Alembic 初始迁移。
- `agents`、`agent_versions`、`runs`、`spans`、`run_evidence`。
- `evaluations`、`datasets`、`dataset_cases`、`evaluation_jobs`、`evaluation_case_results`。
- `alerts`、`alert_rules`。
- `copilot_sessions`、`copilot_messages`、`copilot_actions`。
- `reports`。
- `scripts/seed_demo_data.py`。
- 核心 RAG 幻觉风险 Demo Run。

验收标准：

- 数据库迁移成功。
- seed 脚本可重复执行。
- seed 后至少有 2 个 Agent、4 个版本、30 条 Runs。
- 核心 RAG 幻觉案例包含 6 个 Span、Evidence 和 Evaluation。

演示价值：

- 后续页面和 API 都有稳定数据来源。

## Phase 2：Runs / Trace 垂直切片

目标：打通第一条主演示链路的读取侧。

当前状态：主体能力已完成。后端 Runs / Trace 读取 API 已完成并有测试覆盖；前端 Runs 页面已支持筛选、搜索、Trace Detail、Span 详情、Evidence / Evaluation / Raw JSON Tab 和 Raw JSON 复制按钮；Docker 镜像级验证和浏览器验证已完成一轮。

交付物：

- Runs API：
  - `GET /api/v1/runs`
  - `GET /api/v1/runs/{run_id}`
  - `GET /api/v1/runs/{run_id}/spans`
  - `GET /api/v1/runs/{run_id}/evidence`
  - `GET /api/v1/runs/{run_id}/evaluation`
- Runs 页面。
- Trace Detail 页面。
- Trace 时间线状态点和耗时条。
- Span 详情面板。
- Evidence Tab。
- Evaluation Tab。
- Raw JSON Tab。
- Runs 核心演示链路自动化验证脚本。

验收标准：

- 可以筛选 RAG 高风险 Run。
- 可以打开上海差旅住宿报销幻觉案例。
- Trace Detail 展示 6 个 Span。
- Trace Detail 可以点击 Span 查看输入、输出和原始 payload。
- Evidence Tab 高亮“650 元/天”无证据结论。
- Evaluation Tab 显示总分 62 和 high 风险。
- `npm run verify:runs` 可以验证第一条 RAG 幻觉风险演示流。

已完成的读取接口：

```text
GET /api/v1/runs
GET /api/v1/runs/{run_id}
GET /api/v1/runs/{run_id}/spans
GET /api/v1/runs/{run_id}/evidence
GET /api/v1/runs/{run_id}/evaluation
```

演示价值：

- 用户能看到 AgentOps 如何还原一次高风险 RAG 运行。

## Phase 3：Trace Ingestion 与 SDK 接入

目标：让外部项目可以上报 Trace。

当前状态：已完成。后端提供 `POST /api/v1/ingest/traces`，使用 `X-AgentOps-Api-Key` 固定 API Key 认证，可接收一个 Run 和多个 Spans；接口会自动创建或复用 Agent / Agent Version，并按 `trace_id` 幂等写入 Run、替换该 Run 下的 Spans。SDK 已提供 `AgentOpsClient.from_env()`、`AgentOpsClient.trace()`、`trace.span()` 和 `AgentOpsLangGraphCallback`，可从环境变量读取接入配置，采集 RAG 手动埋点和 Workflow Agent 节点 / 工具调用 / 审批检查点，记录 Span 输入输出、耗时、异常状态，并在 Trace 结束时同步上报；Span 输入输出默认递归脱敏常见敏感字段，单个字符串超过 8192 字符时会截断并追加标记，且可通过客户端参数或环境变量调整脱敏字段和截断长度，上报失败默认不影响业务主流程。`scripts/verify_sdk_ingest.py` 可用 SDK 发一条测试 Trace，并通过 Runs API 查询确认写入结果；`AGENTOPS_VERIFY_USE_FROM_ENV=true` 模式可验证 `from_env()`、脱敏字段和截断长度配置。批量缓冲和整包大小限制会在后续阶段实现。

交付物：

- `POST /api/v1/ingest/traces`。
- 固定 API Key 认证。
- Agent / Version 自动创建。
- Python SDK：
  - `AgentOpsClient`
  - `AgentOpsClient.from_env()`
  - `trace()`
  - `span()`
- `AgentOpsLangGraphCallback`。
- 可配置基础敏感字段脱敏。
- 可配置超长字符串截断。
- SDK 单元测试。
- RAG 接入示例。
- Workflow 接入示例。

验收标准：

- API 可以接收一个 Run 和多个 Spans，并在数据库中创建或更新 Agent、Version、Run 和 Spans。
- SDK 可以上报一个 Run 和多个 Spans。
- SDK 可以通过环境变量初始化客户端，并默认脱敏 Span 输入输出中的常见敏感字段。
- SDK 可以默认截断 Span 输入输出中的超长字符串。
- 上报失败不会影响业务主流程。
- LangGraph callback 能生成 workflow_node 和 tool_call Span。
- 上报后 Runs 页面能看到新数据。

演示价值：

- 证明平台不是静态 Demo，而是能接入真实 Agent。

## Phase 4：评测与 Worker

目标：打通自动评测和 Dataset 回归评测。

当前状态：已完成。Trace 上报成功后会触发 `run_evaluation_pipeline` 入队；Worker 任务可提取 retrieval / generation Span 中的证据，默认生成规则版 Run Evaluation，也可在 `EVALUATOR_MODE=model_real` 时调用真实 DeepSeek 评测模型，回写 Run 分数和风险等级，并根据启用的告警规则生成 Alert。后端已提供 Datasets、Dataset Cases、Evaluation Jobs 和样本级结果 API；`evaluate_dataset_job` 可执行规则版 Dataset 回归评测并写入 `evaluation_case_results`，汇总通过率、平均分、失败样本数和风险分布，并自动生成关联 Evaluation Job 的 Markdown 评测报告。前端 `/evaluations` 页面已展示 Datasets、Evaluation Jobs、样本级结果和报告，创建任务时会明确展示当前数据集、目标 Agent 和版本，并提供 `verify:evaluations` 演示链路验证脚本。默认演示链路仍使用规则评测，避免外部模型和密钥依赖。

交付物：

- Celery Worker。
- 规则版 Run evaluator。
- `run_evaluation_pipeline`。
- `extract_run_evidence`。
- `evaluate_run`。
- `check_alert_rules`。
- `evaluate_dataset_job`。
- Evaluations API。
- Datasets Tab。
- Evaluation Jobs Tab。
- Job 详情。
- 样本级结果查询。
- 模型客户端。
- RAG evaluator。
- Workflow evaluator。

验收标准：

- Trace 上报后自动触发 Run 级评测。
- Evaluation Job 可以异步执行。
- 样本级结果可以分页查看。
- 从 Run 加入 Dataset Case 可用。
- 规则版评测链路可稳定验证；模型 fake client 测试覆盖合法 JSON、非法 JSON 和 timeout 属于后续模型评测器增强。

演示价值：

- 证明 AgentOps 不只是日志平台，而是有质量评测闭环。

## Phase 5：Copilot 诊断闭环

目标：让 Copilot 能基于证据诊断，并执行确认后的动作。

当前状态：已完成当前 Run 静态诊断、会话消息记录、规则版 SSE 输出骨架、fake/real model diagnoser 插槽与首个确认动作闭环。后端提供 `POST /api/v1/copilot/run-diagnosis`，输入 `run_id` 后读取 Run、Evidence 和 Evaluation，返回中文结构化诊断，并写入 `copilot_sessions`、`copilot_messages` 和 pending `copilot_actions`；该接口可选 `diagnoser=rule|model_fake|model_real`，默认保持规则版输出，`model_fake` 已经过模型提示词载荷、fake client 和结构化输出解析链路，`model_real` 已接入 OpenAI-compatible Chat Completions 客户端、超时、错误分类和手动验证脚本；`POST /api/v1/copilot/sessions/{session_id}/messages:stream` 可基于已生成的诊断消息输出 SSE 事件；`POST /api/v1/copilot/actions/add-to-regression-dataset:confirm` 可在用户确认后幂等写入 Dataset Case，并将 action 更新为 executed。前端 Runs 右侧 Copilot 面板已接入当前选中 Run，并展示快捷问题、证据引用、业务风险、优化建议、流式诊断文本、会话标识和“加入回归测试集”确认按钮。

当前后端实现已拆分为 `context_builder`、`rule_diagnoser`、`model_diagnoser` 和 `orchestrator`：上下文构造、规则诊断、模型诊断器接口、prompt payload、结构化输出校验、模型错误分类和会话/action/SSE 编排相互隔离。

开发者可通过 `python scripts/verify_copilot_model_real.py` 手动验证 `diagnoser=model_real` 路径，也可通过 `python scripts/verify_deepseek_evaluator.py` 手动验证真实 DeepSeek 评测模型路径。这类验证不进入默认前端演示链路，也不要求进入 CI；缺少 `MODEL_API_KEY` 时会给出明确中文提示，真实模型失败时不会伪造诊断或评测记录。

交付物：

- Copilot API：
  - sessions
  - messages
  - SSE stream
  - actions confirm
- Copilot 右侧面板。
- Copilot 全屏页。
- Evidence 面板。
- Actions 面板。
- “加入回归测试集”可确认动作。
- 基于当前 Run 的高风险诊断。
- 静态规则版 Run 诊断接口：
  - `POST /api/v1/copilot/run-diagnosis`
- Copilot 会话消息读取接口：
  - `GET /api/v1/copilot/sessions/{session_id}/messages`
- 规则版 SSE 输出接口：
  - `POST /api/v1/copilot/sessions/{session_id}/messages:stream`
- 当前 Run 加入回归测试集确认接口：
  - `POST /api/v1/copilot/actions/add-to-regression-dataset:confirm`

验收标准：

- 在 Trace Detail 中询问“这次运行为什么高风险？”可以获得结构化诊断，并通过 SSE 事件流式展示；后续接入真实模型生成。
- 回答引用当前 Run 的 Evidence 和 Evaluation。
- Evidence 面板能显示引用对象。
- 建议动作以 pending 状态展示并写入 `copilot_actions`；用户确认后可幂等加入 Dataset，并将 action 更新为 executed。
- Copilot 不在无数据或模型失败时伪造诊断。

演示价值：

- 形成第一条完整闭环：发现问题 -> 证据诊断 -> 建议 -> 沉淀测试样本。

## Phase 6：Overview、Agents、Alerts、Reports

目标：补齐主页面，形成完整产品体验。

当前状态：已完成 MVP。Dashboard API 已返回核心指标、风险趋势、Agent 风险排行和最近异常；Agents API 已覆盖 Agent 列表、详情、版本和健康摘要；Alerts / Alert Rules 支持列表、详情、确认、标记解决和规则阈值更新；Reports 支持列表、Markdown 详情和保存，Dataset 评测完成后由 Worker 自动生成评测报告。前端 `/overview`、`/agents`、`/alerts` 已从占位页升级为真实页面，`/evaluations` 已补充 Reports 区域、报告下载和当前任务一键生成报告入口，并新增 `verify:overview`、`verify:agents`、`verify:alerts` 和 `verify:reports` 演示链路验证脚本。

交付物：

- Dashboard API。（已完成）
- Overview 页面。（已完成）
- Agents API 和页面。（已完成）
- Agent 详情页。（已用右侧详情区承载）
- Alerts API 和页面。（已完成）
- Rules Tab。（已用规则阈值区承载）
- Reports API。（已完成）
- Reports Tab。（已用 `/evaluations` Reports 区域承载）
- Markdown 报告保存和查看。（已完成 API 保存、Worker 自动评测报告、页面查看和下载）

验收标准：

- Overview 显示 8 个核心指标、趋势、排行、最近异常。
- Agents 页面显示接入状态、版本和健康摘要。
- Alerts 页面支持确认和标记解决。
- Rules Tab 支持启用禁用、阈值和时间窗口配置。
- Reports Tab 可查看评测、异常诊断和版本对比报告。

演示价值：

- 产品从单条链路升级为完整 AgentOps 控制台。

## Phase 7：测试、文档与演示打磨

目标：让项目达到可开源、可部署、可展示的成品状态。

当前状态：已完成第一版并持续打磨前端体验。后端、Worker、SDK、前端构建和页面级 Demo 验证均已纳入质量门；`/copilot` 已升级为全屏诊断工作区；控制台导航、运行追踪、评测中心、告警中心和诊断助手页面已完成中文化与局部滚动体验优化；工作台已提供“打开演示功能 / 关闭演示功能”开关，关闭时只显示真实接入 Agent 与配置入口，打开时同时显示 Demo 数据和真实接入 Agent；总览页已补充指标悬停释义、自适应指标栅格、风险趋势进度条口径说明、次数占比与百分比标签、待处理事项优先级、可拖拽诊断助手侧栏和局部连续对话；右侧诊断助手已支持清空当前对话、Enter 发送、自动滚动到底部，并按总览、评测、告警和诊断工作区切换快捷问题；README、部署指南、SDK 接入指南、Demo 演示脚本、架构文档和数据模型文档已同步维护。

交付物：

- 后端测试。
- Worker 测试。
- SDK 测试。
- 前端关键组件测试。
- Playwright E2E。
- Docker Compose 冒烟测试。
- README 完善。
- 部署指南。
- SDK 接入指南。
- Demo 演示脚本。
- 架构说明和数据模型说明。

验收标准：

- 核心测试通过。
- Docker Compose 一键启动成功。
- E2E 跑通第一条 RAG 幻觉风险演示流。
- 文档能指导用户启动项目、查看 Demo、接入 SDK。
- GitHub 仓库不包含本地环境文件、真实密钥或生产敏感配置。

演示价值：

- 使用者可以看到完整、专业、可运行的开源项目。

## 第一版 MVP 完成标准

MVP 完成时必须具备：

- Docker Compose 一键部署。
- Demo 模式可用。
- Overview、Agents、Runs、Trace Detail、Evaluations、Alerts、Copilot 页面可用。
- 核心 RAG 幻觉风险案例可完整演示。
- SDK 能接入真实 RAG 或 Workflow Agent。
- Run 级评测和 Dataset 级评测可用。
- Copilot 能基于证据输出诊断并执行确认动作。
- README、部署指南、SDK 接入指南、架构文档完整。

## 建议实现顺序

1. Phase 0：项目骨架与基础设施。
2. Phase 1：数据模型、迁移与 Demo Seed。
3. Phase 2：Runs / Trace 垂直切片。
4. Phase 5 的一部分：当前 Run Copilot 诊断和加入回归测试集。
5. Phase 4：评测与 Worker。
6. Phase 3：Trace Ingestion 与 SDK 接入。
7. Phase 6：补齐 Overview、Agents、Alerts、Reports。
8. Phase 7：测试、文档与演示打磨。

说明：Phase 3 和 Phase 4 可以根据开发节奏交换，但第一条演示链路应优先完成。

## 近期维护完成项（2026-05-17）

- 真实接入视图已清理 Demo、测试、探针和 SDK 验证数据，只保留真实 Agent。
- 已补齐真实 RAG Agent 和 Workflow Agent 的 Token、成本、Evaluation 与页面解释口径。
- Overview 和 Agents 页面已把“未评估”和“无高风险运行”从 0 分、绿色风险标签中区分出来。
- 诊断助手已支持页面范围内连续问答和流式展示，运行诊断报告仍以 Evaluation 为前置条件。
- 前端说明性悬停卡片已统一为延迟出现的白色说明框，并减少重复弹层。

## 下一阶段建议

- 增加后台或页面入口，用于对历史未评估 Run 批量补评。
- 完善 Workflow 专用评测指标，降低 RAG 术语在业务流程 Agent 诊断中的出现频率。
- 引入正式模型价格表，按模型、输入 token 和输出 token 计算成本。
- 增强 Agent Version 对比，包括版本启用时间、Prompt 指纹、配置摘要和质量变化趋势。
- 让页面验证脚本对已有真实数据更稳健，降低本地数据状态差异带来的误报。
