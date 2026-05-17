# 产品说明

## 产品定位

AgentOps Copilot 是一个面向企业 AI Agent 的可观测、自动评测与智能诊断平台。它让复杂 Agent 的执行过程可追踪、质量可评估、异常可诊断、优化可落地。

## 主要用户

MVP 主要服务 AI Agent 开发者，同时为企业 AI 应用负责人提供轻量管理视角。

- AI Agent 开发者：查看 Trace、诊断错误、对比版本、审查评测结果、优化 Prompt 或工具行为。
- 企业 AI 应用负责人：查看成功率、成本、延迟、自动化率、风险事件和整体业务价值。

## MVP 范围

第一版聚焦三个核心能力：

1. 运行可观测：采集并展示 RAG 和流程 Agent 的运行轨迹。
2. 自动评测：对每次运行和测试集执行质量评分。
3. 诊断 Copilot：回答异常原因、质量趋势和优化机会。

## 初始接入策略

MVP 同时接入两个既有企业 AI 应用，但第一版只覆盖核心链路：

- RAG 助手：采集用户问题、检索结果、生成答案、引用、延迟、成本和评测分数。
- 业务流程 Agent：采集 LangGraph 节点执行、工具调用、状态流转、人工审批状态、错误、延迟和评测分数。

## 用户体验方向

MVP 使用三栏式工作台：

- 左侧：Agent、环境、时间范围、版本、状态和风险筛选。
- 中间：总览指标、运行列表、Trace 详情、评测结果和版本对比。
- 右侧：常驻诊断 Copilot，用于异常分析、评测总结和优化建议。

## 主导航

产品包含六个主页面和一个上下文详情页：

- 总览：平台级指标、健康趋势、成本、延迟和风险摘要。
- Agent 管理：已注册 Agent、版本、接入状态和配置。
- 运行记录：执行历史、筛选、搜索、状态和质量信号。
- 评测：评测任务、测试集、指标、模型裁判输出和报告。
- 告警：异常行为、失败聚类、风险事件和建议动作。
- Copilot：深度诊断和报告生成工作区。
- Trace Detail：从运行记录打开，展示 Span、LLM 调用、检索结果、工具调用、错误和评测证据。

## Overview 总览页

总览页第一屏展示不超过 8 个核心指标，覆盖技术健康、质量风险、成本和业务状态：

- 总运行次数。
- 成功率。
- 平均评测分。
- 高风险运行数。
- 幻觉风险率。
- 工具调用失败率。
- 平均延迟。
- 估算成本。

更多细分指标通过趋势图、Agent 排名和详情入口承载，避免首页堆砌过多数字。

总览页还包含：

- 健康趋势图：成功率、平均评测分、高风险运行数和估算成本趋势。
- Agent 风险排行：风险最高、失败最多、成本最高或延迟最高的 Agent。
- 最近异常与待处理事项：最新告警、高风险运行和 Copilot 建议动作。

时间范围支持最近 1 小时、24 小时、7 天、30 天和 Demo 数据全量。自定义时间范围第一版不实现，但需要在接口和前端状态中预留。

Agent 筛选支持全部 Agent、按类型筛选和按单个 Agent 筛选。环境字段保留，但不作为 Overview 第一版必做筛选项。

Overview 保持右侧常驻 Copilot 面板，并自动继承当前时间范围和 Agent 筛选上下文。

## Runs 运行记录页

运行记录页展示 Run 的时间、Agent、类型、版本、用户输入、状态、风险等级、总分、失败原因、告警数、耗时、Token 和估算成本。列表应保持高可读性，复杂证据进入 Trace Detail 展示。

Runs 支持按时间范围、Agent、状态、风险等级、分数范围、失败原因、Agent 类型、版本和是否有关联告警进行筛选。

Runs 顶部展示当前筛选范围内的运行数、成功率、平均评测分、高风险运行数和平均延迟。

点击 Run 后，中间主内容区切换为 Trace Detail，左侧筛选和右侧 Copilot 保持不变，并保留原筛选条件。

Runs 页右侧 Copilot 根据上下文动态切换：未选中 Run 时分析当前筛选结果；选中 Run 后诊断当前运行，并提供生成回归测试用例、创建评测任务和版本对比等快捷动作。

Runs 搜索支持用户输入、Trace ID 和错误信息。第一版不做 JSONB 全量全文搜索。

## Trace Detail 运行详情页

Trace Detail 采用混合结构：顶部展示 Run 概览；下方左侧展示 Trace 时间线，右侧展示当前 Span 详情；评测、证据和 Raw JSON 通过 Tab 承载。该页面用于还原 Agent 执行全过程，并为 Copilot 诊断提供证据。

Trace 时间线使用状态点和耗时条展示 Span 状态与性能。当前选中、高风险和失败 Span 需要有清晰但克制的视觉反馈。

Span 详情分为摘要、结构化输入输出和原始 JSON 折叠区三层，兼顾可读性和深度调试。

RAG Evidence Tab 展示检索文档、引用映射和无证据结论高亮，用于解释 groundedness、citation coverage 和 hallucination risk。

Evaluation Tab 展示核心指标、总分、风险等级、模型裁判理由和优化建议，使单条 Run 的质量判断可解释、可行动。

Raw JSON Tab 展示格式化原始数据，支持复制和字段折叠，用于开发者深度排查。

Trace Detail 的 Copilot 快捷问题覆盖诊断、证据和修复三类，并必须引用当前 Run 的 Trace、Evidence 或 Evaluation 数据。

## Evaluations 评测页

评测页包含 Datasets、Evaluation Jobs 和 Reports 三个 Tab，分别用于管理测试集、查看评测任务和沉淀 Markdown 报告。

Datasets Tab 支持创建 Dataset、添加测试样本，以及从已有 Run 加入测试样本。第一版不做导入导出。

Dataset 样本字段包含输入、预期行为、标签、Agent 类型、评测标准、来源 Run 和扩展元数据。

Evaluation Jobs Tab 展示任务名称、状态、Agent、版本、Dataset、触发方式、通过率、平均分、失败样本数、创建时间和完成时间。创建任务时，页面必须明确展示当前数据集、样本数量、目标 Agent、运行环境和版本，避免用户不知道任务将由哪个对象执行。

Evaluation Job 详情展示任务摘要、指标分布、失败样本和 Copilot 总结，用于判断当前版本质量和发布风险。

Reports Tab 第一版展示评测报告、异常诊断报告和版本对比报告。Evaluation Job 执行完成后，Worker 会自动生成并保存一份评测报告；页面也提供基于当前任务一键重新生成报告摘要和下载 Markdown 的入口。周质量报告留到后续版本。

Evaluations 页右侧 Copilot 根据当前 Tab 动态提供 Dataset 覆盖分析、评测任务总结和报告生成快捷问题。

## Agents Agent 管理页

Agents 页展示 Agent 资产、运行健康和接入状态，包括名称、类型、状态、负责人、当前版本、环境、接入方式、最近上报时间、成功率、平均评测分和高风险数。

Agent 详情页包含基本信息、版本列表、健康趋势和最近异常，并提供进入 Runs、Evaluations 和版本对比的快捷入口。

Agents 页提供 RAG SDK 和 LangGraph callback 两类接入指引，包括 API endpoint、认证方式、trace_id 传递方式和最小代码片段。

Agents 页右侧 Copilot 根据是否选中 Agent 动态提供接入诊断、健康分析和版本优化问题。

## Alerts 告警页

Alerts 页包含 Alerts 和 Rules 两个 Tab，分别用于查看异常告警事件和配置内置规则阈值。第一版不做独立事故管理。

告警不是高风险本身。高风险运行是评测结果，表示某次 Run 的风险等级较高；告警是规则触发后的处理事项，通常由高风险、失败率、幻觉风险、成本异常、延迟异常或引用缺失等条件生成，用来进入人工跟进队列。

Alerts Tab 展示标题、严重级别、状态、触发时间、关联 Agent、关联 Run、规则类型、证据摘要、负责人和建议动作。

Rules Tab 支持查看内置规则、启用或禁用规则、调整阈值、调整时间窗口和设置默认严重级别。前端页面对应“规则阈值”区域，当前可视化编辑入口仍在规划中；后端修改入口为 `PATCH /api/v1/alert-rules/{rule_id}`，可调整 `enabled`、`thresholds`、`window_minutes` 和 `severity`。第一版不做完整规则条件编辑器。

告警状态支持 open、acknowledged 和 resolved。第一版支持确认告警和标记解决，负责人分配和评论后续再做。

页面指标口径为：待处理告警表示 `status=open`，紧急告警表示 `severity=critical`，启用规则表示当前正在运行的告警规则。

Alerts 页 Copilot 根据当前 Tab 提供告警解释、处理建议和规则优化问题。对于“高风险次数是什么水平”“启用规则在哪里设置”这类系统问题，回答应采用 Agent 管理员口吻：解释指标含义、当前占比、是否需要处理、建议查看的页面，以及规则设置入口。

## Copilot 全屏诊断页

Copilot 全屏页采用诊断工作区结构：左侧历史会话和 Prompt Library，中间对话区，右侧 Evidence / Actions 面板。它用于跨 Agent 深度诊断、报告生成、异常趋势分析和半自动操作确认。

Copilot 全屏页支持按 Agent、时间范围和对象设置诊断范围，范围会作为回答上下文。

Prompt Library 是可复用的问题模板集合，分为异常诊断、评测分析和优化建议三组。

Copilot 的证据引用通过右侧 Evidence 面板展示。用户点击回答中的引用时，Evidence 面板高亮对应 Run、Span、Evaluation、Alert 或 Dataset Case。

Actions 面板支持评测、告警和报告相关的可确认动作。所有写操作必须在用户确认后执行。

历史会话用于查看和切换已发生的诊断对话；对话区需要局部滚动，避免长回答撑开整个页面；证据与动作面板记录助手回答引用的依据和需要人工确认的操作。

## 后端架构

MVP 使用 FastAPI + Celery + Redis：

- FastAPI API 服务负责看板 API、Trace 接收、Agent 配置、评测请求、Copilot 对话和告警查询。
- Celery Worker 负责异步评测、异常检测、失败聚类和报告生成。
- PostgreSQL 保存 agents、runs、spans、evaluations、alerts、datasets、copilot sessions 和 reports。
- Redis 作为 Celery broker。

## 模型策略

设计上区分评测模型和 Copilot 模型，以便未来分别调优质量和成本。MVP 部署时两个角色可以都指向同一个 DeepSeek Chat 模型，降低配置复杂度。

## 评测指标

MVP 为 RAG 和流程 Agent 分别设计核心指标，然后统一归一化为总分和风险等级。

RAG 指标：

- Answer relevance：回答是否回应用户问题。
- Groundedness：回答是否由检索证据支撑。
- Citation coverage：关键结论是否有引用。
- Hallucination risk：是否存在无依据或高风险内容。

流程 Agent 指标：

- Task completion：任务是否完成到正确状态。
- Tool correctness：工具选择和参数是否合理。
- Step order：流程顺序是否符合业务规则。
- Risk compliance：审批、权限和高风险动作规则是否被遵守。

## Trace 采集策略

- RAG 助手使用 SDK 显式埋点，围绕检索、生成、引用提取、错误处理、延迟和成本计算记录 Span。
- 业务流程 Agent 使用 LangGraph callback 采集节点执行、状态流转、工具调用、错误和审批检查点。
- FastAPI middleware 补充请求级元数据，例如 endpoint、status code、latency 和 correlation id。

## 数据存储策略

Trace 和评测数据使用 PostgreSQL 的结构化字段 + JSONB 混合模型。状态、延迟、成本、分数、风险等级、Agent 版本和时间戳等字段用于高效查询；LLM messages、检索文档、工具参数、模型响应和 LangGraph 状态快照等灵活证据保存在 JSONB 中。

## 前端技术

控制台沿用既有企业 AI 项目的前端技术栈：

- Next.js 14。
- React。
- TypeScript。
- Tailwind CSS。
- TanStack Query。
- lucide-react。

## 后端技术

后端沿用既有企业 AI 项目的 Python 技术栈：

- FastAPI。
- SQLAlchemy 2.x。
- Alembic。
- Pydantic。
- PostgreSQL。
- Celery。
- Redis。

## 视觉设计方向

MVP 使用浅色企业 SaaS 控制台风格，并加入高级、克制、优雅的交互。

界面气质：

- 专业可信。
- 安静高级。
- 信息密度高但秩序清楚。
- 动效细腻，服务于定位和反馈。

设计原则：

- 使用克制的浅色调、精准边框和少量强调色。
- 表格、Trace 树、指标卡和 JSON 证据必须紧凑且可读。
- 为面板切换、行展开、Trace 聚焦、Copilot 流式输出和确认操作添加细腻动效。
- 避免营销式首页、大面积装饰渐变、低信息密度大屏和泛 AI 风格视觉。

## 工作台布局

主工作台使用三栏布局：

- 左侧 280px：导航、筛选、Agent 范围和保存视图。
- 中间自适应：指标、运行列表、Trace 详情、评测结果和告警证据。
- 右侧 420px：常驻 Copilot 面板，用于快捷问题、诊断、建议和确认操作。

## 响应式策略

MVP 桌面优先，兼容平板：

- 桌面端：完整三栏工作台。
- 平板端：压缩为两栏，筛选区可折叠，Copilot 保持可用。
- 手机端：不是第一版主要目标。

## 部署

MVP 支持 Docker Compose 一键部署：

- frontend。
- backend。
- worker。
- postgres。
- redis。
- nginx。

## 访问模式

MVP 支持两种访问模式：

- Demo 模式：提供内置 Agent、Trace、评测、告警和 Copilot 示例，方便快速体验。
- 管理员登录：提供更完整的本地或部署演示体验。

完整 RBAC 留到后续版本。

## Demo 数据策略

MVP 同时支持内置 Demo 数据和可选真实接入：

- 内置 Demo 数据保证开源用户一键启动后可以完整体验。
- 真实接入模式允许既有 RAG 助手和业务流程 Agent 上报真实 Trace。
- UI 需要明确区分当前查看的是 Demo 数据还是真实接入数据。

Demo 数据应包含足够真实的案例：

- RAG 成功案例：强检索证据和完整引用。
- RAG 警告案例：弱检索、引用缺失、部分回答和高延迟。
- RAG 失败案例：无依据结论、无关检索、拒答不匹配和生成错误。
- 流程 Agent 成功案例：节点、工具和审批处理正确。
- 流程 Agent 警告案例：工具较慢、重试成功、元数据不完整。
- 流程 Agent 失败案例：工具参数错误、跳过审批、API 失败、状态异常和高风险动作拦截。

## Copilot 行动边界

Copilot 在 MVP 中是半自动的：

- 可以查询观测和评测数据。
- 可以分析异常并解释原因。
- 可以生成优化建议、报告和回归测试用例草稿。
- 可以准备评测任务和告警规则建议。
- 创建评测任务、保存告警规则或修改配置前必须经过用户确认。

Copilot 不能静默修改 Agent 配置、关闭告警或执行外部业务动作。

## Copilot Prompt Library

MVP 内置三类快捷问题。

异常诊断：

- 为什么今天失败率升高？
- 哪些运行最值得优先排查？
- 本周主要失败原因是什么？
- 哪个工具最容易失败？

评测分析：

- 生成本周评测报告。
- 对比 RAG v1 和 v2 的质量。
- 找出高幻觉风险样本。
- 哪些测试集没有通过？

优化建议：

- 如何降低幻觉率？
- 如何减少工具调用失败？
- 哪些 Prompt 需要优化？
- 根据最近失败案例生成回归测试用例。

## 版本对比

MVP 支持轻量版本对比：

- 对比成功率、平均评测分、风险分布、延迟、成本和失败分类。
- RAG 版本对比突出 groundedness、citation coverage 和 hallucination risk。
- 流程 Agent 版本对比突出 task completion、tool correctness、step order 和 risk compliance。
- 第一版不做流量分流和统计显著性检验。

## 告警规则

MVP 包含内置告警规则和可配置阈值：

- 失败率升高。
- 高幻觉风险比例升高。
- 工具调用失败率升高。
- 延迟异常升高。
- 成本异常升高。
- 风险合规失败。
- RAG 引用缺失率升高。

第一版不做完整自定义规则引擎。

## 报告生成

MVP 在页面中生成 Markdown 报告：

- 周质量报告。
- 评测报告。
- 异常运行诊断报告。
- Agent 版本对比报告。
- 失败聚类总结。

PDF 和多格式导出不属于第一版范围。

## Dataset 管理

MVP 包含轻量 Dataset 管理：

- 创建 RAG 和流程 Agent 测试集。
- 添加包含输入、预期行为、标签和元数据的测试样本。
- 针对指定 Agent 和版本运行评测。
- 查看通过率、指标分数、失败样本和建议。

Dataset 版本管理、样本审核和导入导出暂不包含在第一版。

## 评测执行方式

MVP 支持两种评测路径：

- Run 级评测：对新上报或历史运行记录进行评测。
- Dataset 级评测：手动触发指定 Dataset、Agent 和版本的回归评测。

这同时覆盖线上质量监控和发布前回归测试。

## 开发策略

MVP 采用垂直切片开发，而不是先分别堆前端或后端。第一条切片完成一个端到端流程：

1. 准备 Demo 数据。
2. 展示 Runs 列表。
3. 打开 Trace Detail。
4. 展示评测结果。
5. 让 Copilot 基于选中 Run 做诊断。

当前实现进度：

- 工程骨架、基础设施、核心数据模型和 Demo seed 已完成。
- 第一条 RAG 幻觉风险案例已写入 Demo 数据，并可通过 Runs / Trace API 查询。
- Runs / Trace 读取侧已完成第一条垂直切片，包含运行列表、运行详情、Span、Evidence、Evaluation、Raw JSON 和 Runs 页面核心交互。
- Phase 5 当前 Run Copilot 诊断闭环已完成第一段：规则版诊断、SSE 回放骨架、会话消息、action 审计、加入回归测试集确认动作、`model_fake` / `model_real` 诊断器插槽和真实模型手动验证脚本。
- Phase 3 已完成第一版真实接入闭环：`POST /api/v1/ingest/traces`、固定 API Key 认证、Agent / Version 自动创建、按 `trace_id` 幂等写入 Run + Spans、Python SDK 手动埋点、`from_env()` 环境变量初始化、`AgentOpsLangGraphCallback` 轻量适配层、可配置基础敏感字段脱敏、可配置超长字符串截断和 `scripts/verify_sdk_ingest.py` 写入验证脚本。
- Phase 4 评测与 Worker MVP 已完成：Trace 上报后触发 `run_evaluation_pipeline` 入队，Worker 可提取 Evidence、默认生成规则版 Evaluation，也可通过 `EVALUATOR_MODE=model_real` 接入真实 DeepSeek Run 级模型评测，回写 Run 风险摘要，并按启用规则生成基础 Alert；后端提供 Datasets、Dataset Cases、Evaluation Jobs 和样本级结果 API，Evaluation Job 完成后会自动生成 Markdown 评测报告；前端 `/evaluations` 页面可展示 Dataset、评测任务、样本级结果和报告。
- Phase 6 已完成 MVP：后端提供 Dashboard、Agents、Alerts、Alert Rules 和 Reports API，支持总览指标、Agent 健康摘要、告警处理、规则阈值更新、报告列表、Markdown 详情读取和报告保存；前端 `/overview`、`/agents`、`/alerts` 已升级为真实页面，`/evaluations` 已补充 Reports 区域、报告下载、当前任务一键生成报告入口，并提供 `verify:overview`、`verify:agents`、`verify:alerts` 和 `verify:reports` 演示验证脚本。
- Phase 7 已完成第一版成品化收尾：`/copilot` 已升级为全屏诊断工作区，展示会话列表、Prompt Library、对话区、Evidence / Actions 面板和安全边界；公开文档已补充部署指南、SDK 接入指南和 Demo 演示脚本，并新增 `verify:copilot` 页面级验证脚本。

## 第一条 Demo 切片

第一条垂直切片使用“差旅 / 报销制度”的 RAG 幻觉风险案例：

- 用户询问差旅或报销政策。
- 检索返回部分相关证据。
- 生成回答包含未被证据支持的内容，或遗漏关键约束。
- 自动评测标记高幻觉风险和较低 groundedness。
- Trace Detail 展示检索证据、生成输出和裁判理由。
- Copilot 解释风险，并给出检索、Prompt 和引用校验优化建议。

Copilot 回答结构：

1. 给出诊断结论。
2. 引用 Trace 和评测证据。
3. 说明业务风险。
4. 给出具体优化动作。

第一条切片需要展示：

- Run 基本信息。
- 用户问题。
- Trace 时间线。
- 检索证据和引用状态。
- 生成答案和无引用结论高亮。
- RAG 四项评测指标、总分和风险等级。
- Copilot 诊断结论、证据、业务风险和优化动作。
- 需要用户确认的半自动操作，例如加入回归测试集或创建评测任务。

## 真实接入维护口径（2026-05-17）

- 产品同时支持 Demo 演示视图和真实接入视图。真实接入视图只统计通过 SDK 或 Trace Ingestion API 接入的 Agent。
- 真实接入视图会过滤 Demo、历史测试、探针和 Phase/WorkerDataset 测试评测数据；这些数据可用于开发验证，但不应混入真实业务页面。
- 平均分、风险等级和运行诊断报告来自自动评测结果；没有评测结果时统一显示“未评估”，并保留 Trace、Span、Token 和成本查看能力。
- Agent 版本展示业务 Agent 上报的 `agent_version`，用于追踪模型、Prompt、工具或流程规则变更后的质量差异。
- 高风险数为 0 时使用“无高风险运行”的中性表达，表示当前筛选范围内没有高风险运行，而不是一个绿色风险标签。
