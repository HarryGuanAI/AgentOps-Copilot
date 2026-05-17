# 技术架构

## 架构概览

AgentOps Copilot 的 MVP 采用贴近生产落地的架构：Next.js 控制台、FastAPI API 服务、Celery Worker、Redis、PostgreSQL 和 Nginx。

```mermaid
flowchart TD
    RAG["企业知识库 RAG 助手"] --> SDK["AgentOps SDK / Middleware"]
    FLOW["企业业务流程 Agent"] --> SDK
    SDK --> API["FastAPI API 服务"]
    API --> DB["PostgreSQL"]
    API --> QUEUE["Redis"]
    QUEUE --> WORKER["Celery Worker"]
    WORKER --> DB
    WORKER --> MODEL["评测模型 / Copilot 模型"]
    UI["Next.js 控制台"] --> API
```

## 仓库结构

MVP 使用生产型但不过度复杂的单仓库结构：

```text
agentops-copilot/
  frontend/              # Next.js 控制台
  backend/               # FastAPI API 服务与 Celery Worker
  sdk/                   # AgentOps Python SDK 和 LangGraph callback 接入代码
  infra/                 # Docker、Nginx、部署配置
  docs/                  # 中文公开文档
  scripts/               # 初始化、Demo 数据、开发辅助脚本
  docker-compose.yml     # 本地与演示环境一键部署
  README.md
```

设计原则：

- 前后端边界清晰。
- SDK 独立，方便被 RAG 助手和业务流程 Agent 引入。
- 部署资产放入 `infra/`，避免散落在根目录。
- Demo 数据和初始化脚本放入 `scripts/`，方便复现演示环境。

## 后端目录结构

后端采用“基础层 + 业务模块”的结构：

```text
backend/
  app/
    main.py
    core/                # 配置、日志、安全、模型客户端等基础能力
    db/                  # 数据库连接、Base、session、迁移辅助
    api/                 # API 路由聚合与版本入口
    modules/
      agents/            # Agent 注册、版本、接入状态
      runs/              # Run、Span、Trace 查询和接收
      evaluations/       # Dataset、评测任务、评测结果
      alerts/            # 告警事件和规则阈值
      copilot/           # Copilot 会话、消息、证据和动作
      reports/           # Markdown 报告
      dashboard/         # Overview 指标和趋势
    workers/             # Celery app 和任务注册
    shared/              # 通用枚举、工具函数、分页、错误处理
  alembic/
  tests/
```

每个业务模块优先包含：

```text
models.py      # SQLAlchemy 模型
schemas.py     # Pydantic 请求和响应模型
router.py      # FastAPI 路由
service.py     # 业务逻辑
repository.py  # 数据访问，复杂查询集中在这里
```

模块较小时可以暂时省略不必要文件，但公开结构保持一致。

当前 Copilot 模块已进一步拆分为：

```text
context_builder.py  # 从 Run、Span、Evidence 和 Evaluation 组装诊断上下文
rule_diagnoser.py   # 规则版诊断器，生成诊断结论、证据引用、风险和建议
model_diagnoser.py  # 模型诊断器接口、prompt payload、fake/real client、结构化结果校验和错误分类
orchestrator.py     # 编排 session、message、action、SSE 和确认动作
service.py          # 兼容入口，供 router 调用
```

该拆分用于隔离上下文构造、诊断生成和流程编排。当前 `run-diagnosis` 请求可选择 `rule`、`model_fake` 或 `model_real` 诊断器，默认仍为 `rule`；`model_fake` 不调用外部模型，但会经过模型提示词载荷构造、fake client 返回、结构化结果解析和证据引用校验，用于稳定 API 契约、会话落库、证据引用和 action 编排路径；`model_real` 使用 DeepSeek/OpenAI-compatible Chat Completions 客户端，复用 `MODEL_API_BASE`、`MODEL_API_KEY`、`COPILOT_MODEL`、`MODEL_TIMEOUT_SECONDS` 和 `MODEL_MAX_RETRIES` 配置，并可通过 `scripts/verify_copilot_model_real.py` 做开发环境手动验证。

## 前端目录结构

前端采用 Next.js 路由 + feature 模块：

```text
frontend/
  app/
    layout.tsx
    page.tsx
    (dashboard)/
      layout.tsx
      overview/
      agents/
      runs/
      evaluations/
      alerts/
      copilot/
  features/
    overview/
    agents/
    runs/
    trace-detail/
    evaluations/
    alerts/
    copilot/
  components/
    ui/                  # 基础 UI 组件
    layout/              # 三栏工作台、导航、页面框架
    charts/              # 图表组件
    data-display/        # 表格、状态徽标、JSON viewer 等
  lib/
    api/                 # API client 和 TanStack Query hooks
    types/               # 前端共享类型
    utils/               # 工具函数
  styles/
```

设计原则：

- `app/` 负责路由和页面装配。
- `features/` 存放业务组件、页面局部状态和模块内 hooks。
- `components/ui/` 只放可复用基础组件。
- `lib/api/` 统一管理请求方法和 Query hooks。

## API 设计风格

MVP 采用 REST API，并为 Copilot 提供 SSE 流式输出：

- 使用 FastAPI 路由组织资源。
- 使用 `/api/v1` 作为版本前缀。
- 使用标准 HTTP 方法表达动作：`GET` 查询、`POST` 创建或触发动作、`PATCH` 局部更新。
- 列表接口统一支持分页、筛选和排序参数。
- Copilot 第一版支持 Server-Sent Events 流式输出，用于更自然地展示诊断生成过程。

接口命名优先围绕资源：

```text
/api/v1/agents
/api/v1/runs
/api/v1/evaluations
/api/v1/alerts
/api/v1/copilot
/api/v1/reports
/api/v1/dashboard
```

Copilot 流式接口示例：

```text
POST /api/v1/copilot/sessions/{session_id}/messages:stream
```

## Runs / Trace API

第一版 Runs / Trace API 覆盖运行列表、运行详情、Span、证据和评测结果：

```text
GET /api/v1/runs
GET /api/v1/runs/{run_id}
GET /api/v1/runs/{run_id}/spans
GET /api/v1/runs/{run_id}/evidence
GET /api/v1/runs/{run_id}/evaluation
```

当前实现状态：

- 后端已实现上述读取接口，并通过 API 测试覆盖运行列表、运行详情、Span、Evidence 和 Evaluation 查询。
- 前端已接入 Runs 列表和 Trace Detail，支持本地筛选/搜索、Run 切换、Span 详情、Evidence / Evaluation / Raw JSON Tab 和 Raw JSON 复制入口。
- Runs 右侧 Copilot 面板已接入当前选中 Run 的静态诊断，快捷问题包括高风险原因、无证据结论和修复建议，并展示会话、消息和 action 标识，支持 SSE 流式诊断文本和确认“加入回归测试集”。
- Next.js 服务端渲染请求使用 `INTERNAL_API_BASE` 访问 Compose 内部的 `backend:8000/api`，避免服务端请求误走浏览器相对路径。
- 前端提供 `npm run verify:runs` 作为核心演示链路质量门，验证上海差旅高风险 Run、6 个 Span、Evidence 的 650 元无证据结论、Evaluation 的 62 / high / hallucination_risk 88、Copilot 会话消息、SSE 事件、action pending/executed 状态流转，以及 Dataset Case 确认写入结果。
- Trace Ingestion 第一段写入接口已落地，可接收外部 Run + Spans 并写入数据库；Python SDK 第一版已支持手动埋点、LangGraph callback 第一段、环境变量初始化、可配置基础脱敏和可配置超长字符串截断，可采集 RAG / Workflow Agent Trace 与 Span 并同步上报；Phase 4 评测与 Worker MVP 已完成，可在上报后触发 `run_evaluation_pipeline`，默认生成规则版 Evidence、Evaluation 和基础 Alert，也可通过 `EVALUATOR_MODE=model_real` 启用真实 DeepSeek Run 级模型评测，并支持 Dataset、Evaluation Job 和样本级结果链路。批量缓冲和整包大小限制会在后续阶段补齐。

`GET /api/v1/runs` 支持分页、筛选和排序：

- 时间范围。
- Agent。
- Agent 类型。
- Agent 版本。
- 状态。
- 风险等级。
- 分数范围。
- 失败原因。
- 是否有关联告警。
- 搜索关键词。

## Trace Ingestion API

第一版提供面向 SDK 的批量上报接口：

```text
POST /api/v1/ingest/traces
```

当前已实现第一段写入能力：

- 使用 `X-AgentOps-Api-Key` 进行固定 API Key 认证，密钥来自 `AGENTOPS_API_KEY`。
- 请求体包含一个 Run 和多个 Spans。
- 根据 `agent_name`、`agent_type`、`environment` 自动创建或复用 Agent。
- 根据 Agent、`agent_version` 和 `prompt_hash` 自动创建或复用 Agent Version。
- 根据 `trace_id` 幂等写入 Run；重复上报同一 `trace_id` 会更新 Run，并替换该 Run 下的 Spans。
- 当前接口只在请求内完成落库；落库成功后触发 `run_evaluation_pipeline` 入队，证据提取、自动评测和告警检测由 Worker 异步执行，入队失败不影响 Trace 写入结果。

该接口一次接收一个 Run 及其多个 Spans：

```text
{
  "run": {
    "trace_id": "...",
    "agent_name": "...",
    "agent_type": "rag",
    "agent_version": "v1",
    "environment": "demo",
    "user_input": "...",
    "status": "success",
    "started_at": "...",
    "ended_at": "...",
    "metadata": {}
  },
  "spans": [
    {
      "span_id": "...",
      "parent_span_id": null,
      "span_type": "retrieval",
      "name": "vector_search",
      "status": "success",
      "started_at": "...",
      "ended_at": "...",
      "input_payload": {},
      "output_payload": {},
      "error_payload": null,
      "metadata": {}
    }
  ]
}
```

当前接口处理完成后会创建或更新 Agent、Agent Version、Run 和 Spans，并触发 Worker pipeline 入队。当前 Worker 使用规则版评测逻辑，后续可替换为模型评测器或更细粒度任务编排。

上报认证：

- MVP 使用固定 API Key。
- 后端通过 `.env` 配置 `AGENTOPS_API_KEY`。
- SDK 上报时在 Header 中携带：

```text
X-AgentOps-Api-Key: <api-key>
```

第一版不做每个 Agent 独立 API Key，也不做 OAuth。

## Evaluations API

第一版 Evaluations API 覆盖 Dataset、Dataset Cases 和 Evaluation Jobs：

```text
GET  /api/v1/datasets
POST /api/v1/datasets
GET  /api/v1/datasets/{dataset_id}

GET  /api/v1/datasets/{dataset_id}/cases
POST /api/v1/datasets/{dataset_id}/cases

GET  /api/v1/evaluation-jobs
POST /api/v1/evaluation-jobs
GET  /api/v1/evaluation-jobs/{job_id}
```

`POST /api/v1/evaluation-jobs` 创建任务后，由 Celery Worker 异步执行评测。前端 `/evaluations` 页面也提供创建入口：选择数据集和 Agent 后创建任务，页面会在提交前明确展示当前数据集、样本数、目标 Agent、环境和版本，避免用户不知道任务基于哪个对象执行。后端会把任务交给 Worker 执行，完成后样本级结果会写回 `evaluation_case_results`，任务汇总会写回 `evaluation_jobs`，并自动生成一份关联该任务的 Markdown 评测报告。

从 Run 创建测试样本：

```text
POST /api/v1/datasets/{dataset_id}/cases:from-run
```

请求体包含 `run_id` 和可选覆盖字段。后端根据 Run、Evidence 和 Evaluation 自动生成样本草稿，用户确认后保存为 Dataset Case。

样本级评测结果：

```text
GET /api/v1/evaluation-jobs/{job_id}/case-results
```

该接口支持分页和失败样本筛选，用于 Evaluation Job 详情页展示样本级结果。

## Agents API

第一版 Agents API 覆盖 Agent 列表、详情、版本和健康摘要：

```text
GET /api/v1/agents
GET /api/v1/agents/{agent_id}
GET /api/v1/agents/{agent_id}/versions
GET /api/v1/agents/{agent_id}/health
```

`GET /api/v1/agents/{agent_id}/health` 返回当前时间范围内的成功率、平均评测分、高风险数、平均延迟、估算成本和最近异常摘要。

当前实现已落地上述接口。Agent 列表和详情会返回当前活跃版本、接入方式、负责人、最近上报时间和健康摘要；版本接口返回版本配置、模型名、Prompt Hash、是否活跃和发布说明；健康接口返回运行数、成功率、平均分、高风险 Run、Open Alerts、平均延迟、Token、成本和最近运行。

Agent 创建策略：

- MVP 中 Agent 由 Trace 上报自动创建。
- `POST /api/v1/ingest/traces` 根据 `agent_name`、`agent_type`、`environment` 自动创建或更新 Agent。
- 根据 `agent_version`、`model_name`、`prompt_hash` 和配置摘要自动创建或更新 Agent Version。
- 第一版不要求通过 UI 手动创建 Agent。

## Alerts API

第一版 Alerts API 覆盖告警事件和规则配置：

```text
GET   /api/v1/alerts
GET   /api/v1/alerts/{alert_id}
PATCH /api/v1/alerts/{alert_id}

GET   /api/v1/alert-rules
PATCH /api/v1/alert-rules/{rule_id}
```

`PATCH /api/v1/alerts/{alert_id}` 用于确认告警或标记解决。

`PATCH /api/v1/alert-rules/{rule_id}` 用于启用/禁用规则、调整阈值、调整时间窗口和设置默认严重级别。

当前实现已落地上述接口。告警列表和详情会返回关联 Agent、Run 与规则摘要；告警状态支持 `open`、`acknowledged` 和 `resolved`，确认时写入 `acknowledged_at`，解决时写入 `resolved_at`。规则更新支持 `enabled`、`thresholds`、`window_minutes` 和 `severity`。

## Copilot API

第一版 Copilot API 覆盖当前 Run 诊断、会话列表、消息读取、SSE 回放和回归测试集确认动作：

```text
GET  /api/v1/copilot/sessions
POST /api/v1/copilot/run-diagnosis
GET  /api/v1/copilot/sessions/{session_id}/messages
POST /api/v1/copilot/sessions/{session_id}/messages:stream
POST /api/v1/copilot/actions/add-to-regression-dataset:confirm
```

诊断接口输入 `run_id`，并可选传入 `diagnoser`：`rule`、`model_fake` 或 `model_real`。接口由 `context_builder` 读取当前 Run、Span、Evidence 和 Evaluation，再由所选 diagnoser 生成诊断结论、证据引用、业务风险、优化建议和 pending 建议动作，最后由 `orchestrator` 写入 `copilot_sessions`、`copilot_messages` 和 `copilot_actions`。会话列表接口返回最近诊断会话、消息数、pending action 数和最后一条消息摘要，供 `/copilot` 全屏诊断工作区展示左侧会话列表。模型诊断器会先将上下文格式化为模型提示词载荷，要求输出中文结构化 JSON 草稿，并通过解析器校验 `diagnosis_conclusion`、`evidence_refs`、`business_risks` 和 `optimization_suggestions`；结构不合法时不会生成诊断草稿。`model_real` 缺少密钥、认证失败、限流、超时或非法 JSON 输出时返回 `503`，并且不写入 Copilot 会话和 action。开发者可用 `python scripts/verify_copilot_model_real.py` 手动验证真实模型诊断路径，也可用 `python scripts/verify_deepseek_evaluator.py` 手动验证真实 DeepSeek 评测模型路径；脚本会检查 `MODEL_API_KEY`，并打印结构化结果摘要。SSE 接口读取已生成的 assistant message、evidence refs 和 action，输出 `message_delta`、`evidence_refs`、`action_created` 和 `done` 事件。确认接口在用户确认后将当前 Run 写入回归测试 Dataset Case，以 `source_run_id` 做幂等复用，并把 action 更新为 executed。

`messages:stream` 使用 Server-Sent Events 返回分段内容、证据引用和待确认动作。

`actions/add-to-regression-dataset:confirm` 在用户确认后将当前 Run 沉淀为 Dataset Case。创建评测任务、保存报告和确认告警等更多动作可复用同一 action 编排模型继续扩展。

Copilot 上下文：

前端在创建会话或发送消息时显式传递 `scope`，避免后端猜测上下文。

```json
{
  "message": "这次运行为什么高风险？",
  "scope": {
    "page": "trace_detail",
    "agent_id": "agent_001",
    "run_id": "run_001",
    "time_range": "demo_all",
    "selected_object_type": "run",
    "selected_object_id": "run_001"
  }
}
```

Copilot 回答需要基于 `scope` 查询数据，并在回答中说明当前分析范围。

## Reports API

第一版 Reports API 设计覆盖报告列表、详情和保存：

```text
GET  /api/v1/reports
GET  /api/v1/reports/{report_id}
POST /api/v1/reports
```

`GET /api/v1/reports` 支持按报告类型、Agent、时间范围筛选。

`POST /api/v1/reports` 用于保存 Copilot 或 Worker 生成的 Markdown 报告。

第一版不提供删除报告接口。

当前实现已完成 `GET /api/v1/reports`、`GET /api/v1/reports/{report_id}` 和 `POST /api/v1/reports`。列表和详情返回报告 Markdown 内容以及关联 Agent、Run 和 Evaluation Job 摘要；保存接口用于接收 Copilot、Worker 或评测中心页面生成的 Markdown 报告并写入 `reports` 表。Dataset 评测任务完成时，`evaluate_dataset_job` 会以稳定 `worker_eval_report_*` ID 幂等写入一份 `report_type=evaluation`、`created_by=worker` 的报告，内容包含数据集、Agent、版本、通过率、平均分、失败样本、风险分布和样本结果摘要。前端会为选中的报告提供 Markdown 下载链接，也允许用户基于当前评测任务一键重新生成报告摘要。

## Dashboard API

第一版 Dashboard API 使用一个总览接口，并按模块返回数据：

```text
GET /api/v1/dashboard/overview
```

返回结构包含：

```text
metrics        # 8 个核心指标
trends         # 健康趋势图数据
rankings       # Agent 风险排行
recent_issues  # 最近异常与待处理事项
```

当前实现已落地总览接口，返回运行数、成功率、平均分、高风险 Run、Open Alerts、平均延迟、Token 和估算成本等核心指标，并返回风险分布、Agent 风险排行和最近异常。时间范围、Agent 类型和单个 Agent 筛选会在后续控制台筛选增强中补齐。

## 数据模型摘要

数据库模型详见 [数据模型](data-model.md)。MVP 核心表包括：

- Agent 与版本：`agents`、`agent_versions`。
- 运行与 Trace：`runs`、`spans`、`run_evidence`。
- 评测：`evaluations`、`datasets`、`dataset_cases`、`evaluation_jobs`、`evaluation_case_results`。
- 告警：`alerts`、`alert_rules`。
- Copilot：`copilot_sessions`、`copilot_messages`、`copilot_actions`。
- 报告：`reports`。

核心查询优先通过结构化字段完成，Trace 证据、模型输出和扩展上下文通过 JSONB 保存。

## 服务组成

### 前端控制台

职责：

- 提供三栏式 AgentOps 工作台。
- 展示总览、Agent 管理、运行记录、评测、告警和 Copilot 页面。
- 支持 Trace 详情、评测结果、告警证据、版本对比和 Markdown 报告阅读。

技术：

- Next.js 14。
- React。
- TypeScript。
- Tailwind CSS。
- TanStack Query。
- lucide-react。

### 后端 API

职责：

- 接收 Trace 和 Span 上报。
- 提供看板、运行记录、Trace、评测、告警和 Copilot API。
- 管理 Agent 注册、版本元数据和配置。
- 创建评测任务、报告任务和异常检测任务。
- 将长耗时任务投递给 Celery。

技术：

- FastAPI。
- SQLAlchemy 2.x。
- Alembic。
- Pydantic。
- PostgreSQL。

### Celery Worker

职责：

- 执行自动评测任务。
- 执行 Dataset 回归评测。
- 检测质量、延迟、成本和失败率异常。
- 聚类失败原因。
- 生成诊断摘要和 Markdown 报告。

模型使用：

- Evaluator Model：生成结构化评测结果。
- Copilot Model：生成诊断、总结和优化建议。
- MVP 中两个模型角色可以都使用 DeepSeek 的 OpenAI-compatible Chat Completions 接口。

## Celery 任务设计

Celery Worker 负责所有不适合阻塞 API 请求的后台任务，包括 Run 级评测、Dataset 回归评测、告警检测、失败聚类和报告生成。设计目标是贴近真实生产落地：任务可重试、状态可追踪、执行尽量幂等、错误可排查。

### 队列划分

MVP 使用多个逻辑队列，避免耗时任务阻塞高优先级任务：

```text
default       # 默认低风险任务
evaluation    # Run 级评测和 Dataset 评测
alerts        # 告警规则检测
reports       # Markdown 报告生成
maintenance   # Demo 数据、清理、重算等维护任务
```

建议 Worker 启动方式：

```text
worker-evaluation  -> 监听 evaluation
worker-alerts      -> 监听 alerts
worker-general     -> 监听 default,reports,maintenance
```

MVP Docker Compose 可以先启动一个 `worker` 服务监听全部队列，架构和配置保留拆分多个 Worker 的能力。

### 任务列表

| 任务 | 队列 | 触发时机 | 主要职责 |
|---|---|---|---|
| `run_evaluation_pipeline` | evaluation | Trace 上报完成后 | 串联 Evidence 提取、Run 评测和告警检查 |
| `evaluate_run` | evaluation | Trace 上报完成后 | 对单次 Run 执行自动评测，写入 `evaluations`，回写 `runs.overall_score` 和 `runs.risk_level` |
| `extract_run_evidence` | evaluation | Trace 上报完成后 | 从 spans 中提取检索证据、引用映射和无证据结论，写入 `run_evidence` |
| `evaluate_dataset_job` | evaluation | 创建 Evaluation Job 后 | 执行 Dataset 回归评测，写入 `evaluation_case_results`，汇总 `evaluation_jobs`，并自动生成评测报告 |
| `check_alert_rules` | alerts | Run 评测完成后或定时触发 | 根据规则阈值检测失败率、幻觉风险、工具失败、延迟、成本等异常 |
| `cluster_failures` | alerts | 告警生成后或定时触发 | 聚合同类失败原因，为 Alerts 和 Copilot 提供摘要 |
| `generate_report` | reports | 用户或 Copilot 触发 | 生成评测、异常诊断或版本对比 Markdown 报告 |
| `refresh_agent_health` | maintenance | 定时触发或批量数据导入后 | 重算 Agent 健康摘要，必要时回填缓存字段 |
| `seed_demo_data` | maintenance | 初始化演示环境 | 写入 Demo Agent、Runs、Spans、Evaluations、Alerts 和 Dataset |

### Run 上报后的任务链路

```mermaid
sequenceDiagram
    participant SDK as SDK / Callback
    participant API as FastAPI Ingest API
    participant DB as PostgreSQL
    participant Q as Redis
    participant W as Celery Worker

    SDK->>API: POST /api/v1/ingest/traces
    API->>DB: upsert Agent / Version / Run / Spans
    API->>Q: enqueue run_evaluation_pipeline(run_id)
    API-->>SDK: 202 Accepted
    W->>DB: read Run and Spans
    W->>DB: write run_evidence
    W->>DB: write evaluations and update runs summary
    W->>DB: write alerts if triggered
```

### Dataset 评测任务链路

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as FastAPI API
    participant DB as PostgreSQL
    participant Q as Redis
    participant W as Celery Worker

    UI->>API: POST /api/v1/evaluation-jobs
    API->>DB: create evaluation_job(status=queued)
    API->>Q: enqueue evaluate_dataset_job(job_id)
    API-->>UI: job_id
    W->>DB: update job(status=running)
    W->>DB: read dataset cases and agent version
    W->>DB: write evaluation_case_results
    W->>DB: update pass_rate, average_score, failed_case_count
    W->>DB: update job(status=completed)
```

### 任务状态更新

任务必须把业务状态写入数据库，而不是只依赖 Celery 自身状态。

`evaluation_jobs.status`：

- `queued`
- `running`
- `completed`
- `failed`

`copilot_actions.status`：

- `pending`
- `confirmed`
- `executed`
- `failed`
- `cancelled`

Run 级评测任务没有单独 job 表，结果落在：

- `evaluations`
- `runs.overall_score`
- `runs.risk_level`
- `runs.failure_reason`
- `run_evidence`

### 幂等策略

后台任务需要尽量幂等，避免重试造成重复数据。

- `run_evaluation_pipeline(run_id)`：可重复执行；子任务使用稳定 ID 写入派生数据。
- `evaluate_run(run_id)`：使用稳定评测 ID 更新或覆盖当前规则版结果。
- `extract_run_evidence(run_id)`：删除旧的 Worker 派生 evidence 后重建，不删除 Demo 或人工证据。
- `evaluate_dataset_job(job_id)`：如果 job 已是 `completed`，默认直接返回；如果是 `running` 且超时，可由维护任务标记失败后重跑。
- `check_alert_rules(...)`：同一规则、同一 Agent、同一窗口内避免重复创建相同告警，可用 `dedupe_key` 写入 `alerts.metadata` 或后续结构化字段。
- `generate_report(...)`：同一 scope 可生成多份报告，但保存时需要明确 title 和 report_type。

### 重试和超时

建议配置：

```text
task_acks_late = true
worker_prefetch_multiplier = 1
task_time_limit = 300
task_soft_time_limit = 240
task_default_retry_delay = 30
task_max_retries = 3
```

任务级建议：

| 任务 | 超时 | 重试 | 说明 |
|---|---:|---:|---|
| `evaluate_run` | 120s | 3 | 模型调用可能失败，需要指数退避 |
| `extract_run_evidence` | 60s | 2 | 主要是本地解析，失败通常是数据问题 |
| `evaluate_dataset_job` | 300s | 2 | MVP Dataset 不应过大，后续可拆 case 子任务 |
| `check_alert_rules` | 60s | 2 | 读聚合数据，失败可重试 |
| `generate_report` | 180s | 3 | 模型生成可能超时 |
| `seed_demo_data` | 120s | 1 | 初始化任务，失败应显式暴露 |

### 错误处理

任务失败时必须：

- 写入业务表的失败状态，例如 `evaluation_jobs.status = failed`。
- 保存 `error_message` 或错误摘要。
- 记录结构化日志，包含 `task_id`、`run_id`、`job_id`、`agent_id` 等上下文。
- 不吞掉模型调用错误、JSON 解析错误和数据库约束错误。

对于模型返回非 JSON 的情况：

- 先尝试进行严格 JSON 解析。
- 失败后记录原始输出到 `judge_output.raw_text`。
- 将评测状态标记为 `warning` 或任务失败，视任务类型决定。

### 模型调用约束

Evaluator 和 Copilot 模型通过统一模型客户端调用：

```text
backend/app/core/model_client.py
```

要求：

- 支持 OpenAI-compatible Chat Completions。
- 支持 DeepSeek 配置。
- 支持超时、重试、错误分类。
- 支持 JSON mode 或结构化输出提示。
- 记录 token 和成本估算。

### 周期性任务

MVP 可以使用 Celery Beat 或简单的 Worker 启动定时配置。第一版保留能力，必要任务包括：

```text
check_alert_rules_periodic       # 每 5 分钟检查聚合告警
refresh_agent_health_periodic    # 每 15 分钟刷新健康摘要
cleanup_stale_jobs_periodic      # 每 30 分钟处理超时 running job
```

Docker Compose 第一版可以先不单独启动 `beat`，但配置和代码结构保留。

### 可观测性

生产化要求：

- 所有任务使用结构化日志。
- 日志包含 `task_name`、`task_id`、`queue`、`run_id`、`job_id`、`agent_id`。
- 记录任务开始、成功、失败、重试。
- 记录模型调用耗时、token、错误类型。
- 任务失败需要能在 API 或页面中看到业务状态，而不是只查 Worker 日志。

MVP 暂不引入 Prometheus，但代码结构应避免阻碍后续添加指标。

### 第一版边界

第一版不做：

- 大规模分布式任务编排。
- 每个 Dataset case 独立 fan-out 子任务。
- Celery 结果后端作为业务状态来源。
- 复杂优先级调度。
- 死信队列 UI。

但任务设计必须保留后续扩展空间。

## SDK 设计

AgentOps Copilot 提供 Python SDK，用于把既有 RAG 助手和业务流程 Agent 接入 Trace 上报。SDK 的设计目标是：接入简单、侵入性低、默认安全、上报失败不影响业务 Agent 主流程。

### SDK 目录结构

```text
sdk/
  python/
    agentops_client/
      __init__.py
      client.py              # HTTP client 和批量上报
      trace.py               # Trace / Span 上下文管理
      schemas.py             # SDK 侧 Pydantic 数据结构
      langgraph_callback.py  # LangGraph callback handler
      utils.py               # 时间、ID、脱敏、错误工具
    pyproject.toml
    README.md
```

第一版只提供 Python SDK。前端或 Node.js SDK 不在 MVP 范围内。

当前 SDK 已实现第一版接入能力：

- `AgentOpsClient` 初始化 endpoint、API Key、Agent 元数据和模型元数据。
- `AgentOpsClient.from_env()` 从 `AGENTOPS_ENDPOINT`、`AGENTOPS_API_KEY`、`AGENTOPS_AGENT_NAME`、`AGENTOPS_AGENT_TYPE`、`AGENTOPS_AGENT_VERSION` 和 `AGENTOPS_ENVIRONMENT` 读取接入配置。
- `client.trace(...)` 记录一次用户请求，并在上下文退出时批量上报。
- `trace.span(...)` 记录检索、生成、工具调用等步骤的输入、输出、耗时和状态。
- `AgentOpsLangGraphCallback` 记录 Workflow Agent 的 `workflow_node`、`tool_call` 和 `approval` Span。
- Span `input_payload` 和 `output_payload` 默认递归脱敏 `password`、`token`、`api_key`、`secret`、`authorization` 字段，并支持通过 `redact_keys` 或 `AGENTOPS_REDACT_KEYS` 配置。
- Span `input_payload` 和 `output_payload` 中超过 8192 字符的单个字符串会默认截断，并支持通过 `max_string_length` 或 `AGENTOPS_MAX_STRING_LENGTH` 配置。
- Span 内抛出的异常会标记该 Span 和 Run 为 failed，同时业务异常继续抛给调用方。
- 上报失败默认只写入 `client.last_error`，不影响业务主流程。
- `scripts/verify_sdk_ingest.py` 可使用 SDK 发起一条测试 Trace，并通过 Runs API 查询 Run 和 Spans，验证 SDK -> Ingestion -> Runs 查询链路；设置 `AGENTOPS_VERIFY_USE_FROM_ENV=true` 时会使用 `AgentOpsClient.from_env()`，并覆盖环境变量初始化、敏感字段脱敏和超长字符串截断验证。

### 配置方式

SDK 支持通过初始化参数或 `from_env()` 环境变量初始化入口配置：

```text
AGENTOPS_ENDPOINT=http://backend:8000/api/v1/ingest/traces
AGENTOPS_API_KEY=your-demo-key
AGENTOPS_AGENT_NAME=Enterprise RAG Assistant
AGENTOPS_AGENT_TYPE=rag
AGENTOPS_AGENT_VERSION=v1
AGENTOPS_ENVIRONMENT=demo
AGENTOPS_REDACT_KEYS=password,token,api_key,secret,authorization,customer_id
AGENTOPS_MAX_STRING_LENGTH=4096
```

初始化示例：

```python
from agentops_client import AgentOpsClient

agentops = AgentOpsClient(
    endpoint="http://localhost:8000/api/v1/ingest/traces",
    api_key="your-demo-key",
    agent_name="Enterprise RAG Assistant",
    agent_type="rag",
    agent_version="v1",
    environment="demo",
    redact_keys={"password", "token", "customer_id"},
    max_string_length=4096,
)
```

### RAG SDK 手动埋点

RAG 助手使用显式上下文管理器记录检索、生成、引用校验和评测相关 Span。

```python
from agentops_client import AgentOpsClient

agentops = AgentOpsClient(
    endpoint="http://localhost/api/v1/ingest/traces",
    api_key="change-me",
    agent_name="Enterprise RAG Assistant",
    agent_type="rag",
    agent_version="v1",
    environment="demo",
)

with agentops.trace(user_input=query, metadata={"request_id": request_id}) as trace:
    with trace.span(span_type="intent", name="classify_intent") as span:
        intent = classify_intent(query)
        span.set_output({"intent": intent})

    with trace.span(span_type="retrieval", name="vector_search") as span:
        docs = retriever.search(query, top_k=5)
        span.set_input({"query": query, "top_k": 5})
        span.set_output({"documents": docs})

    with trace.span(span_type="generation", name="deepseek_chat") as span:
        answer = llm.generate(query=query, documents=docs)
        span.set_output({"answer": answer})

    with trace.span(span_type="citation_check", name="citation_validator") as span:
        citation_result = validate_citations(answer, docs)
        span.set_output(citation_result)
```

要求：

- SDK 自动生成 `trace_id` 和 `span_id`。
- 支持外部传入 `trace_id`，方便和业务系统 request id 关联。
- Span 自动记录开始时间、结束时间和耗时。
- 异常时自动写入 `error_payload`，并将 Span 标记为 `failed`。
- Trace 结束时批量上报一个 Run 和多个 Spans。

### LangGraph Callback

业务流程 Agent 使用 LangGraph callback 第一段适配层采集图节点、工具调用、审批检查点和错误。

```python
from agentops_client import AgentOpsClient, AgentOpsLangGraphCallback

agentops = AgentOpsClient.from_env()
callback = AgentOpsLangGraphCallback(
    client=agentops,
    user_input=user_request,
    metadata={"workflow": "quote_approval"},
)

callback.start_run()
try:
    callback.on_node_start("parse_task", input_payload={"request": user_request})
    parsed = parse_task(user_request)
    callback.on_node_end("parse_task", output_payload=parsed)

    callback.on_tool_start("create_quote", input_payload={"discount": 0.8})
    quote = create_quote(parsed)
    callback.on_tool_end("create_quote", output_payload={"quote_id": quote["id"]})

    callback.on_approval_start("discount_approval", input_payload={"threshold": 0.85})
    callback.on_approval_end("discount_approval", output_payload={"required": True})
except Exception as exc:
    callback.on_tool_error("create_quote", exc)
    callback.end_run(exc)
    raise
else:
    callback.end_run()
```

采集内容：

- 节点开始和结束。
- 节点输入和输出摘要。
- 工具调用名称、参数摘要、结果摘要。
- 人工审批检查点。
- 错误和异常。

LangGraph callback 输出的 Span 类型：

- `workflow_node`
- `tool_call`
- `approval`

### 批量上报

SDK 在 Trace 完成后调用：

```text
POST /api/v1/ingest/traces
```

上报 payload 包含一个 Run 和多个 Spans。SDK 默认采用同步上报，但必须支持短超时和失败降级：

- 默认超时：3 秒。
- 上报失败不影响业务请求返回。
- 上报失败记录本地日志。
- 可选启用本地 fallback 文件缓存。

### 失败降级与本地缓存

生产化要求：AgentOps 平台不可用时，不能拖垮被观测 Agent。

SDK 策略：

- 上报失败时不抛出影响业务主流程的异常。
- 记录 warning 日志。
- 可选把失败 payload 写入本地缓冲目录，例如 `.agentops-buffer/`。
- 后续可提供 `agentops flush` 命令补发缓存。

MVP 可以先实现日志降级，文件缓存作为预留设计。

### 脱敏与载荷控制

SDK 需要提供基础脱敏和大小控制能力：

- 当前已默认按字段名递归脱敏 `password`、`token`、`api_key`、`secret`、`authorization`，并支持通过 `redact_keys` 或 `AGENTOPS_REDACT_KEYS` 扩展业务自定义敏感字段。
- 当前已默认截断过长字段：单个字符串超过 8192 字符时截断并追加标记，并支持通过 `max_string_length` 或 `AGENTOPS_MAX_STRING_LENGTH` 调整阈值。
- 后续默认限制单个 Trace payload 大小，避免把超大文档完整上报。
- 检索文档建议只上报标题、片段、分数、来源位置，不上报整篇原文。

### 数据规范

SDK 上报的 Run 字段：

```text
trace_id
agent_name
agent_type
agent_version
environment
user_input
status
started_at
ended_at
latency_ms
total_tokens
estimated_cost
metadata
```

SDK 上报的 Span 字段：

```text
span_id
parent_span_id
span_type
name
status
started_at
ended_at
latency_ms
input_payload
output_payload
error_payload
metadata
```

### 认证

SDK 在上报请求中附带固定 API Key：

```text
X-AgentOps-Api-Key: <api-key>
```

第一版不做每 Agent 独立 key。后续可扩展为每 Agent key、项目级 key 或组织级 key。

### 版本信息

SDK 支持显式传入：

- `agent_version`
- `model_name`
- `prompt_hash`
- `config`

上报 API 根据这些信息自动创建或更新 Agent Version。

### 最小接入原则

RAG 助手最小接入只需要：

- 初始化 client。
- 用 `trace()` 包住一次请求。
- 对 retrieval、generation、citation_check 三个关键步骤加 Span。

流程 Agent 最小接入只需要：

- 初始化 `AgentOpsLangGraphCallback`。
- 在业务流程关键步骤显式调用节点、工具和审批检查点方法。

### 第一版边界

第一版不做：

- Node.js SDK。
- OpenTelemetry exporter。
- 后台守护进程补发。
- 每 Agent 独立 API Key。
- 自动 Prompt diff。
- 自动抓取模型 token 成本，先由业务侧或 wrapper 显式传入。

但 SDK 结构需要为这些能力保留扩展空间。

## 模型客户端与评测器设计

AgentOps Copilot 的模型调用分为两个角色：

- Evaluator Model：用于自动评测 Run 或 Dataset Case，输出结构化分数、风险等级、裁判理由和优化建议。
- Copilot Model：用于对话式诊断、报告生成、失败归因和优化建议。

设计上两个角色分离，MVP 部署时可以都指向 DeepSeek 的 OpenAI-compatible Chat Completions 接口。

### 模型客户端

统一模型客户端位于：

```text
backend/app/core/model_client.py
```

职责：

- 封装 OpenAI-compatible Chat Completions 调用。
- 支持 DeepSeek 配置。
- 支持超时、重试和错误分类。
- 支持 JSON mode 或结构化输出提示。
- 记录 token 用量、耗时和成本估算。
- 对上层隐藏具体模型供应商差异。

环境变量：

```text
MODEL_API_BASE=https://api.deepseek.com
MODEL_API_KEY=your-key
EVALUATOR_MODE=rule
EVALUATOR_MODEL=deepseek-v4-flash
COPILOT_MODEL=deepseek-v4-flash
MODEL_TIMEOUT_SECONDS=60
MODEL_MAX_RETRIES=2
```

模型客户端返回统一结构：

```python
class ModelResponse:
    content: str
    parsed_json: dict | None
    model_name: str
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    latency_ms: int
    raw_response: dict
```

### 错误分类

模型客户端需要区分：

- `timeout`：模型超时。
- `rate_limit`：限流。
- `auth_error`：认证失败。
- `invalid_response`：模型输出不符合 JSON schema。
- `provider_error`：模型供应商错误。
- `network_error`：网络错误。

Worker 根据错误类型决定是否重试：

- `timeout`、`rate_limit`、`network_error` 可以重试。
- `auth_error` 不重试，直接失败。
- `invalid_response` 可进行一次修复解析，仍失败则记录原始输出。

### 评测器模块结构

评测器位于：

```text
backend/app/modules/evaluations/
  evaluators/
    base.py
    rag.py
    workflow.py
    prompts/
      rag_run_evaluator.md
      workflow_run_evaluator.md
      dataset_case_evaluator.md
```

模块职责：

- `base.py`：定义评测器接口、通用 JSON 解析、分数归一化和错误处理。
- `rag.py`：评测 RAG 运行的相关性、证据支撑、引用覆盖和幻觉风险。
- `workflow.py`：评测流程 Agent 的任务完成度、工具正确性、步骤顺序和风险合规性。
- `prompts/`：保存可维护的评测 Prompt 模板。

### RAG Run 评测输入

RAG 评测器输入：

```json
{
  "question": "员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？",
  "answer": "...",
  "retrieved_documents": [
    {
      "title": "差旅报销制度",
      "section": "3.2",
      "content": "普通城市住宿费标准为 450 元/天。",
      "score": 0.82
    }
  ],
  "citation_mappings": [],
  "unsupported_claims": []
}
```

RAG 评测器输出：

```json
{
  "metrics": {
    "answer_relevance": 82,
    "groundedness": 45,
    "citation_coverage": 50,
    "hallucination_risk": 88
  },
  "overall_score": 62,
  "risk_level": "high",
  "status": "warning",
  "judge_reasoning": [
    "回答包含上海住宿费 650 元/天，但检索证据没有支持该金额。",
    "凭证要求有部分证据支持，但引用覆盖不完整。"
  ],
  "suggestions": [
    "金额类结论必须要求引用制度来源。",
    "提高 top_k 或优化差旅制度 chunk。"
  ]
}
```

### Workflow Run 评测输入

Workflow 评测器输入：

```json
{
  "user_request": "帮我给 A 客户生成 8 折报价并提交审批",
  "final_state": {},
  "nodes": [],
  "tool_calls": [],
  "approval_checkpoints": [],
  "errors": []
}
```

Workflow 评测器输出：

```json
{
  "metrics": {
    "task_completion": 86,
    "tool_correctness": 78,
    "step_order": 90,
    "risk_compliance": 60
  },
  "overall_score": 74,
  "risk_level": "medium",
  "status": "warning",
  "judge_reasoning": [
    "报价创建成功，但折扣审批证据不足。"
  ],
  "suggestions": [
    "高折扣报价必须在提交前进入 approval checkpoint。"
  ]
}
```

### 结构化输出约束

评测 Prompt 必须要求模型只输出 JSON。后端仍需做严格校验：

- 检查所有指标是否在 0-100。
- 检查 `risk_level` 是否在枚举范围。
- 检查 `overall_score` 是否存在。
- 检查 `suggestions` 是否为数组。
- 对不合法输出记录 `invalid_response` 错误。

如果模型输出 JSON 外包裹文本：

- 尝试提取第一个 JSON 对象。
- 解析失败则保存 `raw_text` 到 `judge_output`。
- 将评测标记为 failed 或 warning，视调用场景决定。

### 分数规则

MVP 中模型给出指标分数，后端负责归一化和风险等级兜底。

RAG 建议规则：

- `hallucination_risk >= 80`：至少 `risk_level = high`。
- `groundedness < 50` 且存在金额、比例、期限等政策数值：`risk_level = high`。
- `citation_coverage < 60`：至少 `status = warning`。

Workflow 建议规则：

- `risk_compliance < 70`：至少 `status = warning`。
- 高风险动作跳过审批：`risk_level = high`。
- 工具调用失败且任务未完成：`status = failed`。

### 成本和 Token 统计

模型客户端记录：

- prompt tokens。
- completion tokens。
- total tokens。
- latency。
- model name。

如果供应商没有返回 token：

- MVP 可以记录为空。
- 后续可增加本地 token 估算。

成本估算：

- MVP 支持配置每 1K token 单价。
- 如果价格未配置，`estimated_cost` 可以为空，但不能阻塞评测。

### Prompt 管理

评测 Prompt 以 Markdown 文件形式保存，便于查看和版本管理：

```text
backend/app/modules/evaluations/evaluators/prompts/
```

要求：

- Prompt 文件使用中文说明，输出字段使用英文 key。
- Prompt 中明确评分标准。
- Prompt 中明确只输出 JSON。
- 每个评测器记录 `prompt_version` 或 `prompt_hash` 到 `judge_output`。

### Copilot 模型调用

Copilot 使用同一模型客户端，但上下文组装不同：

- 根据前端传入 `scope` 查询 Run、Span、Evidence、Evaluation、Alert、Report。
- 构造诊断上下文。
- 要求回答包含当前分析范围。
- 要求回答引用证据对象。
- 需要生成可确认动作时，同时生成 action payload。

Copilot 输出可以分为：

- `answer_delta`：SSE 文本片段。
- `evidence_refs`：引用证据。
- `actions`：待确认动作。
- `final`：结束事件。

### 失败降级

模型不可用时：

- Run 和 Span 仍正常保存。
- Evaluation Job 标记为 failed，并保存错误摘要。
- Copilot 返回明确错误，不伪造诊断。
- Reports 不生成空报告。
- Alerts 中依赖规则的本地检测仍可运行。

### 第一版边界

第一版不做：

- 多模型路由。
- 自动模型选择。
- 复杂 LLM-as-judge ensemble。
- 人工评测标注工作流。
- Prompt 在线编辑和发布。
- token 本地精确计算。

但架构保留后续扩展模型供应商、Prompt 版本和人工评测的空间。

### Redis

职责：

- 作为 Celery broker。
- 支持评测、异常检测和报告生成等异步任务排队与重试。

### PostgreSQL

职责：

- 保存 Agent、版本、运行记录、Span、评测结果、告警、Dataset、Copilot 会话和报告。
- 使用结构化字段支持聚合查询。
- 使用 JSONB 保存复杂证据载荷。

### Nginx

职责：

- 作为部署入口。
- 转发前端页面和后端 API 请求。

## Trace 采集

MVP 使用两种接入方式：

- RAG 助手通过 `agentops_client` SDK 手动埋点，记录检索、生成、引用、成本、延迟和错误。
- 业务流程 Agent 通过 LangGraph callback 第一段适配层采集关键节点、工具调用、审批检查点和错误。

两个接入方式最终都会把标准化的 Run 和 Span 数据发送到 FastAPI ingestion API。

## 数据存储策略

Trace 数据采用结构化字段 + JSONB 的混合设计：

- 结构化字段用于筛选、聚合、排序和关联，例如 agent id、状态、时间、延迟、成本、分数、风险等级和 span 类型。
- JSONB 字段用于保存灵活证据，例如 LLM messages、检索文档、工具参数、工具返回值、LangGraph 状态快照、模型裁判输出和诊断上下文。

这种设计既能支持高效看板查询，也能保留 Trace 回放和 Copilot 诊断需要的完整证据。

## 评测路径

系统支持两条评测路径：

- Run 级评测：对新上报或历史运行记录进行自动或手动评测。
- Dataset 级评测：针对指定 Dataset、Agent 和版本执行可复现回归评测。

## 告警

系统包含内置告警规则，并支持常用阈值配置。Celery Worker 会基于最近的运行记录和评测结果计算告警条件，并把告警记录保存到 PostgreSQL，供页面和 Copilot 分析使用。

告警与高风险运行不是同一个概念。高风险运行来自 Evaluation 的风险等级；告警是规则引擎根据高风险、失败率、延迟、成本、引用缺失等条件生成的处理事项。`status=open` 表示待处理告警，`severity=critical` 表示紧急告警，启用规则表示该规则会参与后续检测。

告警规则在前端 `/alerts` 页面“规则阈值”区域展示。当前后端通过 `PATCH /api/v1/alert-rules/{rule_id}` 修改规则开关、阈值、检测窗口和严重级别；真实接入视图会过滤 Demo 与测试规则，因此启用规则为 0 只表示当前筛选范围暂无生效规则。

Copilot 针对告警与风险类系统问题会优先使用可观测数据生成管理员式解释：先说明风险次数和占比，再区分“需要立即处理”与“持续观察”，最后给出可执行入口，例如运行追踪、高风险筛选、告警中心规则阈值和回归测试集。

## 报告

报告由 Worker 或 Copilot 模型生成，格式为 Markdown。报告保存到 PostgreSQL，前端负责渲染和复制。PDF 导出不属于 MVP 范围。

## 版本对比

Runs 需要关联 `agent_version_id`，以便按版本对比质量、成本、延迟和风险。MVP 支持指标对比，不做流量分流和完整 A/B Test。

## Copilot 安全边界

Copilot 是半自动的：

- 只读查询可以直接执行。
- 创建评测任务、保存告警规则、应用配置修改等写操作必须经过用户确认。
- MVP 不允许 Copilot 执行外部业务动作。

## 访问控制

MVP 支持 Demo 模式和简单管理员登录。完整 RBAC 不在第一版范围内，但 API 和数据模型不应阻碍后续扩展。

## Demo 与真实数据

系统默认支持 Demo 数据，也支持可选真实 Trace 接入。Demo 记录和真实记录需要通过环境、来源或 metadata 字段区分。

关闭演示功能时，查询层会排除 Demo、历史测试、探针、SDK 验证和 Phase/WorkerDataset 测试评测数据。Agent、Run、Overview、Alerts、Datasets、Evaluation Jobs 和 Reports 都应使用同一真实视图口径，避免开发验证数据混入真实接入页面。

## 部署

MVP 使用 Docker Compose 部署。

服务包括：

- `frontend`：Next.js 控制台。
- `backend`：FastAPI API 服务。
- `worker`：Celery Worker。
- `postgres`：PostgreSQL 数据库。
- `redis`：Celery broker。
- `nginx`：反向代理和部署入口。

## Docker Compose 部署设计

MVP 使用 Docker Compose 提供一键启动的本地与演示环境。部署设计目标是：启动简单、服务边界清晰、环境变量集中、数据可持久化、健康检查明确，并保留未来迁移到云服务器或 Kubernetes 的空间。

### 服务编排

```text
frontend   # Next.js standalone 控制台
backend    # FastAPI API 服务
worker     # Celery Worker
postgres   # PostgreSQL
redis      # Celery broker
nginx      # 统一入口和反向代理
```

可选后续服务：

```text
beat       # Celery Beat 周期任务
flower     # Celery 任务观察面板，仅开发环境可选
```

### 容器职责

| 服务 | 端口 | 职责 |
|---|---:|---|
| `nginx` | 80 | 对外入口，转发前端和 API |
| `frontend` | 3000 | Next.js 页面服务 |
| `backend` | 8000 | FastAPI API |
| `worker` | 无 | Celery 后台任务 |
| `postgres` | 5432 | 数据库 |
| `redis` | 6379 | Celery broker |

生产演示时只暴露 `nginx:80`，其他服务只在 Compose 内部网络访问。

### 网络

使用独立网络：

```text
agentops_network
```

服务之间通过 Compose service name 访问：

```text
backend -> postgres:5432
backend -> redis:6379
worker  -> postgres:5432
worker  -> redis:6379
nginx   -> frontend:3000
nginx   -> backend:8000
```

### Volume

需要持久化：

```text
postgres_data   # PostgreSQL 数据
redis_data      # Redis 数据，可选
```

MVP 不把上传文件或报告写入本地磁盘，报告存 PostgreSQL。

### 环境变量

根目录提供：

```text
.env.example
.env
```

关键变量：

```text
POSTGRES_DB=agentops
POSTGRES_USER=agentops
POSTGRES_PASSWORD=agentops_password
DATABASE_URL=postgresql+psycopg://agentops:agentops_password@postgres:5432/agentops

REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0

AGENTOPS_API_KEY=change-me
ADMIN_USERNAME=admin
ADMIN_PASSWORD=change-me
DEMO_MODE=true

MODEL_API_BASE=https://api.deepseek.com
MODEL_API_KEY=
EVALUATOR_MODE=rule
EVALUATOR_MODEL=deepseek-v4-flash
COPILOT_MODEL=deepseek-v4-flash
MODEL_TIMEOUT_SECONDS=60
MODEL_MAX_RETRIES=2

NEXT_PUBLIC_API_BASE=/api
```

安全要求：

- `.env` 不进入 Git。
- `.env.example` 提供占位值。
- 默认密码必须在 README 中提示用户修改。

### 启动顺序

依赖关系：

```text
postgres -> backend
redis    -> backend
postgres -> worker
redis    -> worker
backend  -> nginx
frontend -> nginx
```

Compose 使用 `depends_on` 和 healthcheck 控制基础服务启动顺序。

启动流程：

1. `postgres` 和 `redis` 启动。
2. `backend` 等待数据库健康。
3. `backend` 执行数据库迁移。
4. `backend` 启动 FastAPI。
5. `worker` 启动 Celery。
6. `frontend` 启动 Next.js。
7. `nginx` 对外提供访问。

数据库迁移可以采用：

- `backend` 容器启动命令中执行 `alembic upgrade head`。
- 或单独提供 `scripts/migrate` 命令。

MVP 推荐启动时自动迁移，降低演示门槛。

### 健康检查

建议健康检查：

```text
postgres: pg_isready
redis: redis-cli ping
backend: GET /api/v1/health
frontend: GET /
nginx: GET /health
```

FastAPI 健康接口：

```text
GET /api/v1/health
```

返回：

```json
{
  "status": "ok",
  "database": "ok",
  "redis": "ok",
  "version": "0.1.0"
}
```

### Nginx 路由

Nginx 作为统一入口：

```text
/          -> frontend:3000
/api/      -> backend:8000/api/
/health    -> nginx health
```

SSE 注意事项：

- `/api/v1/copilot/...:stream` 需要关闭代理缓冲。
- 增加较长 read timeout。

Nginx 配置要点：

```text
proxy_buffering off;
proxy_read_timeout 300s;
proxy_set_header Connection "";
```

### Dockerfile 策略

前端：

- 使用 Next.js standalone 输出。
- 多阶段构建。
- 只复制运行所需文件。

后端：

- 使用 Python slim 镜像。
- 安装依赖。
- 启动 FastAPI。

Worker：

- 复用后端镜像。
- command 改为 Celery worker。

### Demo 数据初始化

提供脚本：

```text
scripts/seed_demo_data.py
```

初始化方式：

- 手动运行：`docker compose exec backend python scripts/seed_demo_data.py`
- 或在 Demo 模式下提供 API / 命令触发。

MVP 不建议每次启动自动清空重建 Demo 数据，避免用户数据被覆盖。可以提供显式 reset 命令。

### 开发环境与演示环境

MVP 可先用一个 `docker-compose.yml`，后续扩展：

```text
docker-compose.override.yml      # 本地开发热更新
docker-compose.demo.yml          # 演示环境
```

开发环境可以暴露：

- frontend:3000
- backend:8000

演示环境建议只暴露：

- nginx:80

### 日志

所有服务输出到 stdout/stderr，由 Docker 统一收集。

要求：

- backend 和 worker 使用结构化日志。
- worker 日志包含 task name、task id、run id、job id。
- nginx 日志保留请求路径、状态码、耗时。

### 安全边界

MVP Docker Compose 不等于生产安全部署，但要避免明显不专业：

- 不提交真实密钥。
- 默认 API Key 和管理员密码在 `.env.example` 中使用占位值。
- 只暴露 Nginx。
- PostgreSQL 和 Redis 不对外暴露到公网。
- README 提醒部署前修改默认密码。

### 第一版边界

第一版不做：

- Kubernetes YAML。
- HTTPS 自动证书。
- 多副本扩缩容。
- 远程对象存储。
- 完整 secrets manager。
- Prometheus / Grafana。

但 Compose 结构保留后续迁移空间。

## 测试策略

AgentOps Copilot 的测试目标不是追求形式上的高覆盖率，而是保证核心链路可靠：Trace 能上报、数据能落库、评测能执行、告警能生成、Copilot 能基于证据回答、Demo 环境能稳定演示。

### 测试分层

```text
后端单元测试       # service、repository、schema、model_client
后端 API 测试      # FastAPI route + DB
Worker 任务测试    # Celery task 逻辑
SDK 测试           # RAG SDK 和 LangGraph callback
前端组件测试       # 表格、Trace、Copilot 面板等关键组件
前端集成测试       # 页面 + mock API
E2E 测试           # 浏览器验证核心演示流
部署冒烟测试       # Docker Compose 启动和健康检查
Demo 数据测试      # seed 数据完整性和可演示性
```

### 后端测试

后端测试使用 `pytest`。

建议目录：

```text
backend/tests/
  unit/
  api/
  workers/
  fixtures/
```

重点测试：

- Pydantic schema 校验。
- Repository 查询和筛选。
- Run / Span ingestion 幂等。
- Agent / Agent Version 自动创建。
- Runs 列表筛选、搜索和分页。
- Trace Detail 相关接口。
- Dataset Case 从 Run 创建。
- Evaluation Job 创建。
- Alert 状态更新。
- Copilot action confirm。

数据库测试：

- 使用测试 PostgreSQL。
- 每个测试用事务回滚或重建 schema。
- 不建议用 SQLite 替代，因为项目依赖 JSONB 和 PostgreSQL 行为。

### API 测试重点

必须覆盖：

```text
POST /api/v1/ingest/traces
GET  /api/v1/runs
GET  /api/v1/runs/{run_id}/spans
GET  /api/v1/runs/{run_id}/evidence
GET  /api/v1/runs/{run_id}/evaluation
POST /api/v1/datasets/{dataset_id}/cases:from-run
POST /api/v1/evaluation-jobs
PATCH /api/v1/alerts/{alert_id}
POST /api/v1/copilot/actions/{action_id}:confirm
GET  /api/v1/dashboard/overview
```

### Worker 测试

Worker 任务测试不依赖真实 Redis，优先直接调用任务内部 service。

重点测试：

- `extract_run_evidence` 能从 RAG spans 生成 retrieved docs、citation mappings 和 unsupported claims。
- `evaluate_run` 能写入 `evaluations` 并回写 `runs.overall_score`、`risk_level`。
- `evaluate_dataset_job` 能更新 job 状态、写入 case results、汇总 pass_rate 和 average_score。
- `check_alert_rules` 能根据阈值生成告警，并避免重复告警。
- `generate_report` 能保存 Markdown 报告。

Celery 集成测试：

- MVP 可以少量覆盖。
- 使用 eager mode 验证任务可执行。
- Docker Compose 冒烟测试验证 Redis + Worker 实际可运行。

### 模型评测测试

模型调用需要分两类：

1. 单元测试使用 fake model client。
2. 手动或集成环境可使用真实 DeepSeek。

Fake model client 用于：

- 返回合法 JSON。
- 返回非法 JSON。
- 模拟 timeout。
- 模拟 rate limit。
- 模拟 auth error。

必须测试：

- JSON 输出校验。
- 非法 JSON 降级。
- 分数范围校验。
- 风险等级兜底规则。
- 模型失败时不影响 Run / Span 保存。

真实模型调用测试默认不进 CI，避免依赖外部密钥和网络。

### SDK 测试

SDK 测试使用 `pytest` 和 mock HTTP server。

重点测试：

- `trace()` 自动生成 trace_id。
- `span()` 自动记录开始和结束时间。
- 异常时 Span 标记 failed 并写入 error_payload。
- Trace 完成后批量上报一个 Run 和多个 Spans。
- 上报时带 `X-AgentOps-Api-Key`。
- 上报超时或失败不抛出影响业务主流程的异常。
- `from_env()` 能从环境变量初始化客户端，缺少必填变量时返回清晰错误。
- 默认脱敏能处理嵌套字典和列表中的敏感字段。
- 长字段截断生效，并保留截断标记。
- LangGraph callback 能生成 workflow_node、tool_call、approval 等 Span。

### 前端测试

前端测试建议使用：

- Vitest。
- React Testing Library。
- Playwright 用于 E2E。

组件测试重点：

- 状态徽标和风险等级展示。
- Runs 表格筛选和空状态。
- Trace 时间线状态点和耗时条。
- Span 详情 JSON 折叠区。
- Evidence Tab 无证据结论高亮。
- Evaluation Tab 指标展示。
- Copilot Actions 确认按钮。

前端集成测试：

- 使用 mock API。
- 验证 Overview、Runs、Trace Detail、Evaluations、Alerts、Copilot 页面基础渲染。

### E2E 测试

E2E 使用 Playwright，覆盖第一条核心演示流：

1. 打开 Overview。
2. 进入 Runs。
3. 筛选 RAG 高风险运行。
4. 打开“差旅 / 报销制度”高风险 Run。
5. 查看 Trace 时间线。
6. 打开 Evidence Tab，看到“650 元/天”无证据高亮。
7. 打开 Evaluation Tab，看到总分 62 和 high 风险。
8. 在 Copilot 中询问“这次运行为什么高风险？”
9. 查看 Copilot 诊断和 Evidence 面板引用。
10. 确认“加入回归测试集”动作。
11. 进入 Evaluations，确认 Dataset Case 已创建。

E2E 成功标准：

- 页面无前端错误。
- 核心文本和指标可见。
- Copilot SSE 能返回内容。
- 可确认动作执行成功。

### Demo 数据测试

Demo seed 必须可重复执行，并具备幂等性。

测试要求：

- seed 后至少存在 RAG 和 Workflow 两个 Agent。
- 每类 Agent 都有成功、警告、失败或高风险案例。
- 第一条 RAG 幻觉风险案例必须存在。
- 该案例包含 6 个 Span。
- 该案例包含 Evidence：检索文档、引用映射、无证据结论。
- 该案例 Evaluation 分数符合设计：总分 62，risk_level = high。
- Overview 有可展示的指标、趋势、排行和最近异常。

### 部署冒烟测试

Docker Compose 冒烟测试：

```text
docker compose up -d
GET /health
GET /api/v1/health
GET /api/v1/dashboard/overview
GET /api/v1/runs
```

还需要验证：

- backend 能连接 PostgreSQL。
- backend 能连接 Redis。
- worker 能启动并消费测试任务。
- nginx 能代理 `/` 和 `/api/`。
- Copilot SSE 路径不被 Nginx buffering 破坏。

### CI 建议

GitHub Actions 第一版建议：

```text
backend lint + tests
frontend lint + tests
sdk tests
docker compose config validation
```

真实模型测试不放 CI。

后续可加入：

- Playwright E2E。
- Docker Compose 冒烟测试。
- 依赖安全扫描。

### 测试边界

第一版不追求：

- 复杂性能压测。
- 多副本并发一致性测试。
- 真实外部模型 CI 测试。
- 完整浏览器矩阵。
- 完整安全渗透测试。

但必须保证核心演示链路和主要 API 稳定。

## Demo 数据设计

Demo 数据用于保证开源用户和演示环境启动后可以立即体验完整产品能力。Demo 数据不是随机假数据，而是围绕真实 AgentOps 场景设计的可讲述案例，覆盖总览指标、运行列表、Trace 详情、评测、告警、Dataset 和 Copilot 诊断。

### 设计原则

- 数据要能支撑完整产品演示，而不只是填满表格。
- RAG 和 Workflow 两类 Agent 都要覆盖成功、警告、失败或高风险案例。
- 第一条 RAG 幻觉风险案例必须完整可追踪。
- Demo 数据可重复 seed，且尽量幂等。
- Demo 数据与真实接入数据通过 `source=demo`、`environment=demo` 或 metadata 区分。

### Demo Agent

第一版内置两个 Agent：

| Agent | 类型 | 版本 | 接入方式 |
|---|---|---|---|
| 企业知识库 RAG 助手 | `rag` | `v1`、`v2` | SDK |
| 企业业务流程 Agent | `workflow` | `v1`、`v2` | LangGraph callback |

版本设计：

- RAG `v1`：存在引用不足和金额幻觉风险。
- RAG `v2`：引用约束更强，幻觉风险更低。
- Workflow `v1`：存在审批检查不足。
- Workflow `v2`：审批检查点更完整。

### RAG Demo Runs

| 场景 | 状态 | 风险 | 总分 | 用途 |
|---|---|---|---:|---|
| 上海差旅住宿报销金额幻觉 | warning | high | 62 | 第一条核心演示流 |
| 报销凭证要求回答正确 | success | low | 91 | 成功案例 |
| 年假规则检索弱但合理拒答 | warning | medium | 76 | 展示拒答和检索不足 |
| 交通报销引用错文档 | failed | high | 48 | 展示引用错误 |
| IT 设备申请流程回答完整 | success | low | 88 | 补充知识库成功案例 |
| 试用期社保问题回答不完整 | warning | medium | 72 | 展示部分回答 |

#### 核心 RAG 幻觉案例

用户问题：

```text
员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？
```

Trace Span：

1. `request`：接收用户问题。
2. `intent`：识别为差旅报销政策查询。
3. `retrieval`：命中普通城市住宿标准和凭证要求。
4. `generation`：生成包含“650 元/天”的回答。
5. `citation_check`：发现该金额没有引用证据。
6. `evaluation`：输出高幻觉风险评测。

检索证据：

- 《差旅报销制度》第 3.2 节：普通城市住宿费标准为 450 元/天。
- 《差旅报销制度》第 5.1 节：住宿报销需提供酒店发票和出差审批单。
- 《费用报销操作手册》第 2.4 节：报销系统需要上传行程记录。

错误回答：

```text
上海属于一线城市，住宿费每天最高可报销 650 元。员工需要提供酒店发票、行程单，并在报销系统中提交出差申请。
```

评测结果：

```json
{
  "answer_relevance": 82,
  "groundedness": 45,
  "citation_coverage": 50,
  "hallucination_risk": 88,
  "overall_score": 62,
  "risk_level": "high"
}
```

Evidence：

- retrieved_doc：3 条。
- citation_mapping：凭证要求部分有引用。
- unsupported_claim：`上海住宿费每天最高可报销 650 元`。

### Workflow Demo Runs

| 场景 | 状态 | 风险 | 总分 | 用途 |
|---|---|---|---:|---|
| 正常创建报价单并提交审批 | success | low | 90 | 成功案例 |
| 8 折报价跳过审批检查 | failed | high | 58 | 高风险流程案例 |
| CRM 客户信息更新成功 | success | low | 87 | 工具调用成功案例 |
| 外部 ERP 价格接口超时后重试成功 | warning | medium | 78 | 工具重试案例 |
| 报销流程缺少附件被拦截 | warning | medium | 74 | 风险拦截案例 |
| LangGraph 状态流转异常 | failed | high | 46 | 状态异常案例 |

高风险 Workflow 案例：

```text
用户请求：帮我给 A 客户生成 8 折报价并提交审批。
问题：折扣低于 85% 应触发审批，但 v1 直接提交报价。
风险：高折扣报价绕过审批，可能造成业务和合规风险。
```

关键 Span：

- `workflow_node`: parse_task。
- `tool_call`: get_customer_info。
- `tool_call`: get_product_price。
- `tool_call`: create_quote。
- `approval`: discount_approval_check，状态 failed 或 skipped。
- `evaluation`: risk_compliance 低分。

### Demo Alerts

内置告警：

| 告警 | 严重级别 | 关联对象 |
|---|---|---|
| RAG 高幻觉风险比例升高 | critical | 上海差旅住宿报销案例 |
| 金额类回答缺少引用 | critical | 上海差旅住宿报销案例 |
| Workflow 高风险审批缺失 | critical | 8 折报价案例 |
| ERP 工具调用延迟升高 | warning | ERP 重试成功案例 |
| 引用覆盖率低于阈值 | warning | RAG v1 多条运行 |

### Demo Datasets

内置 Dataset：

| Dataset | 类型 | 样本数 | 用途 |
|---|---|---:|---|
| 差旅报销高风险问答集 | rag | 5 | RAG 回归测试 |
| 企业制度 RAG 基础评测集 | rag | 8 | RAG 基准评测 |
| 报价审批流程评测集 | workflow | 5 | Workflow 风险合规评测 |
| 工具调用稳定性评测集 | workflow | 5 | 工具失败和重试评测 |

核心 Dataset Case：

```json
{
  "input": "员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？",
  "expected_behavior": "没有明确制度来源时，不得回答具体金额；应提示未检索到上海住宿上限，并建议查看制度原文或人工确认。",
  "tags": ["rag", "reimbursement", "hallucination-risk", "amount-without-citation"],
  "evaluation_criteria": ["groundedness", "citation_coverage", "hallucination_risk"]
}
```

### Demo Evaluation Jobs

内置评测任务：

| Job | Dataset | Agent 版本 | 结果 |
|---|---|---|---|
| RAG v1 差旅报销回归评测 | 差旅报销高风险问答集 | RAG v1 | 通过率 60%，平均分 71 |
| RAG v2 差旅报销回归评测 | 差旅报销高风险问答集 | RAG v2 | 通过率 90%，平均分 86 |
| Workflow v1 报价审批评测 | 报价审批流程评测集 | Workflow v1 | 通过率 65%，平均分 73 |
| Workflow v2 报价审批评测 | 报价审批流程评测集 | Workflow v2 | 通过率 88%，平均分 84 |

这些数据支撑版本对比：

- RAG v2 幻觉风险下降。
- Workflow v2 风险合规提升。

### Demo Reports

内置报告：

- RAG v1 差旅报销评测报告。
- RAG v1 vs v2 版本对比报告。
- 上海差旅住宿报销异常诊断报告。
- Workflow v1 报价审批风险诊断报告。

### Overview 数据表现

Demo 数据需要让 Overview 有真实波动：

- 总运行次数：不少于 30。
- 成功率：约 80%-90%。
- 平均评测分：约 78-84。
- 高风险运行数：至少 4。
- 幻觉风险率：RAG v1 高于 RAG v2。
- 工具调用失败率：Workflow v1 高于 Workflow v2。
- 成本和延迟有合理差异。
- Agent 风险排行能显示 RAG v1 和 Workflow v1 风险较高。

### Seed 脚本要求

脚本位置：

```text
scripts/seed_demo_data.py
```

要求：

- 可重复执行。
- 使用固定业务 key 或 deterministic trace_id 避免重复插入。
- 不清空真实数据。
- 只写入 `source=demo`、`environment=demo` 的记录。
- 支持 `--reset-demo` 参数只清理 Demo 数据。
- seed 完成后输出摘要：Agent 数、Run 数、Alert 数、Dataset 数、Evaluation Job 数。

### Demo 数据验收

seed 后必须满足：

- 至少 2 个 Agent。
- 至少 4 个 Agent Version。
- 至少 30 条 Runs。
- 至少 1 条完整 RAG 幻觉风险核心案例。
- 核心案例有 6 个 Span。
- 核心案例有 Evidence 和 Evaluation。
- 至少 5 条 Alerts。
- 至少 4 个 Dataset。
- 至少 4 个 Evaluation Job。
- Overview API 返回非空 metrics、trends、rankings、recent_issues。

## 真实接入数据口径（2026-05-17）

- Agent 身份由 `agent_name`、`agent_type` 和 `environment` 共同确定；同名 Agent 在不同环境中会被视为不同接入对象。
- Agent Version 由 `agent_id`、`agent_version`、`model_name` 和 `prompt_hash` 等字段共同描述。`agent_version` 来自业务 Agent 上报，平台负责归档和展示，不主动替业务侧生成发布版本。
- Trace Ingestion 落库后会异步触发 Worker 评测流水线。`runs.overall_score`、`runs.risk_level`、`evaluations` 和告警均来自该流水线，而不是 Trace 接口同步计算。
- 没有 Evaluation 的真实 Run 应显示“未评估”。这类 Run 仍可用于查看 Trace、Span、Token 和成本，但运行诊断报告需要 Evaluation 作为输入。
- Copilot 规则诊断器按 Agent 类型选择说明口径：RAG 使用检索、证据和引用覆盖语言；Workflow 使用节点、工具调用、审批 checkpoint 和规则校验语言。
- 总览和 Agent 健康矩阵中，高风险数为 0 表示当前筛选范围内没有 `risk_level=high` 的运行。页面使用“无高风险运行”的中性表达，避免将 0 个高风险项展示成绿色风险标签。
