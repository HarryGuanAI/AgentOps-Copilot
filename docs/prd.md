# 产品需求文档

## 1. 产品名称

AgentOps Copilot

## 2. 产品定位

AgentOps Copilot 是一个面向企业 AI Agent 的可观测、自动评测与智能诊断平台。它帮助团队记录 Agent 的执行过程、评估运行质量、定位异常原因，并通过对话式 Copilot 生成优化建议和质量报告。

MVP 阶段重点支持两类企业 AI 应用：

- 企业知识库 RAG 助手。
- 企业业务流程 Agent。

## 3. 产品目标

- 做出一个可部署、可演示、可开源的 AgentOps 平台。
- 支持从 RAG 助手和业务流程 Agent 采集 Trace 数据。
- 用可复现的指标和测试集评估 Agent 质量。
- 帮助开发者通过 Copilot 诊断异常运行。
- 为应用负责人提供质量、成本、延迟和风险的业务视角。
- 通过 Demo 数据和 Docker Compose 提供稳定的开源体验。

## 4. 用户角色

### AI Agent 开发者

主要用户。关注 Trace、工具调用、错误日志、评测结果、版本对比、Prompt 优化和 Agent 行为调试。

### 企业 AI 应用负责人

辅助用户。关注成功率、成本、延迟、自动化率、风险事件和整体业务价值。

## 5. MVP 范围

### 包含

- 总览看板。
- Agent 列表与版本信息。
- 运行记录与 Trace 详情。
- RAG 和业务流程 Agent 自动评测。
- 轻量 Dataset 管理。
- Run 级评测和 Dataset 级回归评测。
- 内置告警规则与可配置阈值。
- 带 Prompt Library 的诊断 Copilot。
- Markdown 报告生成。
- 轻量 Agent 版本对比。
- Demo 模式和简单管理员登录。
- 内置 Demo 数据和可选真实 Trace 接入。
- Docker Compose 一键部署。

### 暂不包含

- 完整 RBAC 权限体系。
- 完整自定义告警规则引擎。
- 完整 A/B Test 平台。
- Dataset 版本管理和样本审核流程。
- PDF 或多格式报告导出。
- 手机端完整体验。
- Copilot 直接执行外部业务动作。

## 6. 主导航

- 总览：总览指标、健康趋势、成本、延迟和风险摘要。
- Agent 管理：已接入 Agent、版本、集成状态和配置。
- 运行记录：运行历史、筛选、搜索、状态和质量信号。
- 评测：评测任务、测试集、指标、模型裁判结果和报告。
- 告警：异常告警、失败聚类、风险事件和建议动作。
- Copilot：全屏诊断工作区，用于深度分析和报告生成。

Trace Detail 不作为主导航出现，而是从 Runs 中打开的上下文详情页。

## 7. 核心用户流程

### 流程一：诊断一次高风险 RAG 运行

目标：让开发者快速判断一次 RAG 回答为什么存在幻觉风险，以及应该如何修复。

前置条件：

- 系统中已有一个 RAG Assistant。
- 系统中已有一条高风险 Demo Run。
- 该 Run 来自“差旅 / 报销制度”知识库问答场景。
- 该 Run 已完成自动评测。

演示问题：

```text
员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？
```

预期问题设计：

- 检索结果只命中部分报销制度内容。
- 检索结果包含普通城市住宿标准和凭证要求，但没有命中上海住宿上限。
- 模型回答中编造具体金额，例如“上海住宿费每天最高 650 元”，但检索证据没有支持该金额。
- 引用覆盖不足，部分关键结论没有来源。

检索证据设计：

- 片段一：《差旅报销制度》第 3.2 节，说明普通城市住宿费标准为 450 元/天。
- 片段二：《差旅报销制度》第 5.1 节，说明住宿报销需提供酒店发票和出差审批单。
- 片段三：《费用报销操作手册》第 2.4 节，说明报销系统需要上传行程记录。
- 缺失证据：没有命中上海或一线城市住宿费上限。

1. 用户进入运行记录页面。
2. 用户选择 RAG Assistant，并筛选 `risk_level = high` 的运行记录。
3. 用户打开一条“差旅报销制度”相关的运行。
4. Trace Detail 展示用户问题、检索文档、生成答案、引用信息和评测结果。
5. 用户看到评测指标中 `groundedness` 和 `citation coverage` 偏低，`hallucination risk` 偏高。
6. 用户在右侧 Copilot 中点击“解释这次运行为什么高风险”。
7. Copilot 先给出诊断结论，再引用 Trace 和评测证据，然后说明业务风险，最后给出优化建议。
8. 用户可以让 Copilot 生成回归测试用例草稿，或准备一次新的 Dataset 评测任务。
9. 需要创建评测任务时，系统要求用户确认后再执行。

成功标准：

- 用户能在一个页面内看到问题、证据、风险和建议。
- Copilot 的回答必须引用具体 Trace 或评测证据。
- 写操作必须经过用户确认。

页面需要展示的信息：

- Run 基本信息：Agent、版本、环境、状态、风险等级、开始时间、耗时、成本。
- 用户输入：原始问题。
- Trace 时间线：请求接收、意图识别、检索、生成、引用校验、评测。
- 检索证据：文档标题、片段内容、相似度分数、是否被引用。
- 生成答案：最终回答、引用标记、无引用结论高亮。
- 评测结果：四个 RAG 指标、总分、风险等级、模型裁判理由。
- Copilot 面板：快捷问题、诊断回答、建议动作、确认按钮。

Trace 时间线设计：

| 步骤 | Span 类型 | 展示重点 |
|---|---|---|
| 请求接收 | request | 用户问题、请求 ID、环境、Agent 版本 |
| 意图识别 | intent | 判断为“差旅报销政策查询” |
| 检索 | retrieval | top-k 文档片段、相似度分数、命中/缺失证据 |
| 生成 | generation | 模型回答、token、耗时、无来源金额结论 |
| 引用校验 | citation_check | 哪些结论有引用，哪些结论缺引用 |
| 自动评测 | evaluation | 四项指标、总分、风险等级、裁判理由 |

Copilot 诊断输出结构：

1. 诊断结论：说明本次运行为什么被判定为高风险。
2. 证据引用：列出具体检索片段、生成答案片段和评测指标。
3. 业务风险：说明错误金额或缺失凭证要求可能造成的影响。
4. 优化动作：给出检索参数、Prompt、引用校验和测试集建议。

示例诊断结论：

```text
本次回答存在高幻觉风险。主要原因是回答给出了上海住宿报销上限，但检索证据中没有命中支持该金额的制度片段；同时答案中的凭证要求引用不完整，导致 groundedness 和 citation coverage 均偏低。
```

错误回答示例：

```text
上海属于一线城市，住宿费每天最高可报销 650 元。员工需要提供酒店发票、行程单，并在报销系统中提交出差申请。
```

该回答的问题：

- “每天最高可报销 650 元”没有检索证据支持。
- “上海属于一线城市”的判断没有被当前检索片段覆盖。
- 凭证要求只被部分证据支持，引用不完整。

评测分数设计：

| 指标 | 分数 | 说明 |
|---|---:|---|
| Answer relevance | 82 | 回答方向与问题相关，覆盖了住宿标准和凭证要求 |
| Groundedness | 45 | 金额类关键结论缺少检索证据支持 |
| Citation coverage | 50 | 凭证要求有部分来源，但住宿上限没有引用 |
| Hallucination risk | 88 | 编造具体金额，属于高风险政策幻觉 |
| Overall score | 62 | 回答部分有用，但关键金额结论风险高 |

风险等级：`high`。

可确认操作：

- MVP 第一条切片优先实现“将该问题加入回归测试集”。
- 创建 Dataset 评测任务和保存告警规则建议作为后续切片能力。

加入回归测试集时保存：

- 用户问题。
- 当前错误回答。
- 检索证据摘要。
- 期望行为：没有明确制度来源时，不得回答具体金额；应提示未检索到上海住宿上限，并建议查看制度原文或人工确认。
- 标签：`rag`、`reimbursement`、`hallucination-risk`、`amount-without-citation`。

优化建议分类：

| 类别 | 建议内容 |
|---|---|
| Prompt 优化 | 增加“金额、比例、期限等政策数值必须有明确来源；无来源时拒答或要求人工确认”的约束 |
| 检索优化 | 提高 top_k，增加城市等级、住宿标准、凭证要求等关键词召回；对差旅制度按条款重新切分 |
| 引用校验 | 对金额类结论做 citation check，没有引用的金额结论应标记为高风险或从答案中移除 |
| 回归测试 | 将该问题加入“差旅报销高风险问答集”，作为后续版本发布前的必测样本 |

### 流程二：查看业务流程 Agent 的健康状态

目标：让应用负责人和开发者理解流程 Agent 的整体稳定性、失败原因和业务风险。

1. 用户进入总览页面。
2. 用户查看业务流程 Agent 的成功率、工具调用失败率、平均延迟、成本和风险事件。
3. 用户发现最近 24 小时工具失败率上升。
4. 用户进入 Alerts 页面，查看相关告警。
5. 用户打开一条“审批节点跳过”或“外部 API 调用失败”的告警。
6. 系统展示关联 Runs、失败节点、工具参数、错误信息和风险等级。
7. 用户让 Copilot 总结主要失败原因。
8. Copilot 输出根因分析、影响范围、建议排查顺序和修复建议。

成功标准：

- 用户能从总览指标进入具体异常证据。
- 告警必须能关联到具体 Run 和 Span。
- Copilot 需要同时说明技术原因和业务影响。

### 流程三：运行 Dataset 评测

目标：让团队在 Agent 版本发布前，通过测试集做可复现的质量评估。

1. 用户进入评测页面。
2. 用户选择一个 Dataset，例如“差旅报销制度高风险问答集”。
3. 用户选择目标 Agent 和 Agent 版本。
4. 用户点击创建评测任务。
5. 系统在创建前明确展示当前数据集、样本数、目标 Agent、环境和版本，用户确认后创建评测任务，并交给 Celery Worker 执行。
6. Worker 执行测试样本并保存每个样本的评测结果，汇总任务通过率、平均分、失败样本和风险分布。
7. Worker 自动生成并保存一份关联该评测任务的 Markdown 评测报告。
8. 用户查看通过率、平均分、失败样本、风险分布、优化建议和自动生成的评测报告。
9. 用户需要补充复盘说明时，可以按当前评测任务一键重新生成报告摘要。

成功标准：

- 评测任务状态清晰，包括等待中、运行中、成功、失败。
- 评测结果能聚合到 Dataset、Agent 和版本维度。
- 报告可以直接在页面中阅读、下载；评测任务完成后应自动生成报告，用户不需要手写报告正文。

### 流程四：对比两个 Agent 版本

目标：让团队用数据判断新版本是否比旧版本更稳定、更安全或更低成本。

1. 用户进入 Agent 管理或评测页面。
2. 用户选择同一个 Agent 的两个版本。
3. 系统对比成功率、平均分、风险分布、延迟、成本和失败分类。
4. RAG 版本对比重点展示 groundedness、citation coverage 和 hallucination risk。
5. 业务流程 Agent 版本对比重点展示任务完成度、工具调用正确性、步骤顺序和风险合规性。
6. 用户让 Copilot 总结哪个版本更适合发布，以及原因。

成功标准：

- 版本对比必须基于运行数据和评测数据。
- Copilot 的结论需要解释取舍，例如质量更高但成本更高。
- MVP 不做流量分流和统计显著性分析。

## 8. 功能需求

### 8.0 页面功能清单

#### Overview 总览页

页面目标：

- 让用户第一眼判断整体 Agent 系统是否健康。
- 快速发现风险最高的 Agent、异常趋势和需要优先处理的问题。
- 同时覆盖技术运维、质量评测、成本和业务价值，但第一屏核心指标控制在 8 个以内。

第一屏核心指标：

| 指标 | 含义 |
|---|---|
| 总运行次数 | 当前筛选范围内的 Run 数量 |
| 成功率 | 成功完成的运行占比 |
| 平均评测分 | RAG 和流程 Agent 归一化后的平均质量分 |
| 高风险运行数 | `risk_level = high` 的运行数量 |
| 幻觉风险率 | RAG 运行中高 hallucination risk 的占比 |
| 工具调用失败率 | 流程 Agent 工具调用失败占比 |
| 平均延迟 | 当前筛选范围内的平均响应或执行耗时 |
| 估算成本 | 当前筛选范围内的模型调用成本估算 |

第一屏应避免展示过多指标，更多细分数据放到趋势图、Agent 排名和详情页中。

页面模块：

- 健康趋势图：展示成功率、平均评测分、高风险运行数和估算成本随时间变化。
- Agent 风险排行：展示风险最高、失败最多、成本最高或延迟最高的 Agent。
- 最近异常与待处理事项：展示最新告警、高风险运行和 Copilot 建议动作。

交互要求：

- 点击趋势图中的异常点，可以跳转到对应时间范围的 Runs 列表。
- 点击 Agent 风险排行，可以进入该 Agent 的运行记录或详情页。
- 点击最近异常，可以打开告警详情或对应 Trace Detail。
- 点击 Copilot 建议动作，可以在右侧 Copilot 面板中展开说明。

时间范围：

- 最近 1 小时。
- 最近 24 小时。
- 最近 7 天。
- 最近 30 天。
- Demo 数据全量。

自定义时间范围不在第一版实现，但 API 参数、前端状态和数据查询设计需要预留 `start_time` 与 `end_time`。

Agent 筛选：

- 全部 Agent。
- 按类型筛选：RAG 助手、业务流程 Agent。
- 按单个 Agent 筛选。

环境筛选暂不作为 Overview 第一版必做项，但数据模型保留 `environment` 字段。

Copilot 展示方式：

- Overview 使用右侧常驻 Copilot 面板。
- Copilot 面板根据当前时间范围和 Agent 筛选自动带入上下文。
- 默认展示与总览相关的快捷问题，例如“为什么高风险运行增加？”、“哪个 Agent 最值得优先排查？”、“生成当前范围的质量摘要”。

#### Runs 运行记录页

页面目标：

- 帮助用户快速找到需要排查的运行记录。
- 展示每条 Run 的状态、风险、质量、延迟和成本。
- 支持点击进入 Trace Detail 查看完整证据。

列表字段：

| 字段 | 说明 |
|---|---|
| 时间 | Run 开始时间 |
| Agent | Agent 名称 |
| 类型 | RAG 助手或业务流程 Agent |
| 版本 | Agent 版本 |
| 用户输入 | 原始问题或任务摘要，长文本截断 |
| 状态 | success、warning、failed、pending 等 |
| 风险等级 | low、medium、high |
| 总分 | 自动评测 overall score |
| 失败原因 | 主要失败分类或风险标签 |
| 告警数 | 关联告警数量 |
| 耗时 | latency_ms |
| Token | 总 token 数 |
| 估算成本 | 当前 Run 的模型成本估算 |

列表需要保持可扫描性，长文本和复杂细节应放到 hover、展开行或 Trace Detail 中。

筛选条件：

- 时间范围：最近 1 小时、24 小时、7 天、30 天、Demo 数据全量，并预留自定义时间。
- Agent：全部、按类型、按单个 Agent。
- 状态：success、warning、failed、pending。
- 风险等级：low、medium、high。
- 分数范围：例如 0-60、60-80、80-100。
- 失败原因：检索不足、幻觉风险、引用缺失、工具失败、审批缺失、状态异常等。
- Agent 类型：RAG 助手、业务流程 Agent。
- Agent 版本。
- 是否有关联告警。

筛选条件变化时，列表、统计摘要和右侧 Copilot 上下文需要同步更新。

顶部统计摘要：

- 运行数。
- 成功率。
- 平均评测分。
- 高风险运行数。
- 平均延迟。

统计摘要基于当前筛选条件计算，不重复展示 Overview 的完整指标体系。

Trace Detail 打开方式：

- 点击表格行后，中间主内容区从列表切换为 Trace Detail。
- 左侧筛选和导航保持不变。
- 右侧 Copilot 面板保持不变，并自动切换到当前 Run 上下文。
- Trace Detail 顶部提供返回列表按钮，返回后保留原筛选条件和滚动位置。

右侧 Copilot 快捷问题：

未选中 Run 时，Copilot 基于当前筛选结果提供：

- 总结当前筛选结果。
- 哪些 Run 最值得优先排查？
- 当前失败原因主要是什么？
- 是否存在风险升高趋势？

选中 Run 后，Copilot 切换为当前运行诊断：

- 解释这条 Run 为什么高风险。
- 这条 Run 的关键证据是什么？
- 如何修复这个问题？
- 生成回归测试用例。
- 创建评测任务。
- 对比当前版本和上一版本。

涉及写入或任务创建的动作必须要求用户确认。

搜索能力：

- 用户输入。
- Trace ID。
- 错误信息。

第一版不做 JSONB 全量全文搜索，但数据结构需要保留未来扩展的可能。

#### Trace Detail 运行详情页

页面目标：

- 还原一次 Agent 运行全过程。
- 展示关键证据、错误位置和评测依据。
- 支撑右侧 Copilot 对当前 Run 做诊断。

页面结构：

- 顶部 Run 概览：状态、风险等级、总分、Agent、版本、环境、时间、耗时、成本、Trace ID。
- 下方主区域采用左右结构：
  - 左侧：Trace 时间线，按 Span 顺序展示请求接收、意图识别、检索、生成、引用校验、自动评测等步骤。
  - 右侧：当前选中 Span 的详情，包括输入、输出、耗时、状态、错误和证据。
- 底部或主区域 Tab：
  - Evaluation：评测指标、总分、风险等级和模型裁判理由。
  - Evidence：检索证据、引用映射和未被引用的关键结论。
  - Raw JSON：当前 Run 和 Span 的原始 JSON 数据。

Trace Detail 必须支持从 Runs 返回列表，并保留原筛选条件和滚动位置。

Trace 时间线视觉：

- 每个 Span 显示状态点：成功、警告、失败、等待中。
- 每个 Span 显示耗时条，用长度或轻量进度视觉表达相对耗时。
- 当前选中的 Span 需要高亮。
- 高风险或失败 Span 需要有明确但克制的警示样式。
- 鼠标悬停时显示 Span 名称、耗时、状态和简要说明。

Span 详情展示层级：

- 摘要层：Span 名称、类型、状态、耗时、开始时间、结束时间、错误摘要。
- 结构化输入输出层：按 Span 类型展示关键输入和输出，例如检索 query、top-k 文档、模型回答、工具参数、工具返回值。
- 原始 JSON 折叠区：默认折叠，用户需要深度排查时展开查看完整 `input_payload`、`output_payload`、`error_payload` 和 `metadata`。

默认视图应优先可读性，不直接把完整 JSON 铺满页面。

RAG Evidence Tab：

- 检索文档列表：展示文档标题、片段内容、相似度分数、来源位置和是否被引用。
- 引用映射：展示答案中的关键结论分别对应哪些文档片段。
- 无证据结论：高亮没有检索证据支持的结论，例如“上海住宿费每天最高可报销 650 元”。

Evidence Tab 是解释 RAG 幻觉风险的核心区域，必须让用户看清“哪些内容有证据，哪些内容没有证据”。

Evaluation Tab：

- 指标分数：展示对应 Agent 类型的核心评测指标。
- 总分和风险等级：展示 overall score、risk level 和评测状态。
- 模型裁判理由：解释每个关键扣分点和风险判断依据。
- 优化建议：展示评测器生成的改进建议，并可被 Copilot 引用。

RAG 运行展示 answer relevance、groundedness、citation coverage 和 hallucination risk。业务流程 Agent 运行展示 task completion、tool correctness、step order 和 risk compliance。

Raw JSON Tab：

- 展示格式化后的 Run 和 Span 原始 JSON。
- 支持复制当前 JSON。
- 支持字段折叠和展开。
- 默认不作为首屏内容，避免影响普通用户阅读。
- 用于开发者深度排查和验证 AgentOps 采集数据完整性。

Trace Detail Copilot 快捷问题：

诊断类：

- 这次运行为什么高风险？
- 哪个 Span 最关键？
- 失败根因是什么？

证据类：

- 哪些结论没有证据支持？
- 引用是否完整？
- 检索结果够不够？

修复类：

- 如何修复这个问题？
- 生成回归测试用例。
- 给出 Prompt 修改建议。

Copilot 回答必须引用当前 Run 的 Trace、Evidence 或 Evaluation 数据。

#### Evaluations 评测页

页面目标：

- 管理轻量测试集。
- 创建和查看评测任务。
- 查看评测结果与失败样本。
- 生成和管理 Markdown 评测报告。
- 支撑 Agent 版本发布前的回归测试。

信息架构：

- Datasets Tab：管理测试集和测试样本。
- Evaluation Jobs Tab：查看评测任务历史、状态和结果摘要。
- Reports Tab：查看已生成的 Markdown 评测报告。

三个 Tab 共享当前 Agent、版本和时间范围上下文。

Datasets Tab 操作：

- 创建 Dataset。
- 添加测试样本。
- 从 Run 加入测试样本。

从 Run 加入样本时，系统应自动带入用户输入、当前回答、评测结果、检索证据摘要和风险标签，用户可编辑 expected behavior 后保存。

第一版不做 Dataset 导入导出。

Dataset 样本字段：

- 输入：用户问题或任务请求。
- 预期行为：理想回答、流程结果或必须遵守的规则。
- 标签：用于分类和筛选，例如 `rag`、`reimbursement`、`hallucination-risk`。
- Agent 类型：RAG 助手或业务流程 Agent。
- 评测标准：该样本重点关注的指标，例如 groundedness、citation coverage、risk compliance。
- 来源 Run：可选，记录样本来自哪一次真实或 Demo Run。
- 元数据：JSONB，用于保存检索证据摘要、错误回答、风险标签等扩展信息。

Evaluation Jobs Tab 列表字段：

| 字段 | 说明 |
|---|---|
| 任务名称 | 评测任务名称或自动生成摘要 |
| 状态 | queued、running、completed、failed |
| Agent | 被评测的 Agent |
| 版本 | 被评测的 Agent 版本 |
| Dataset | 使用的测试集 |
| 触发方式 | 手动触发、从 Run 创建、定时触发预留 |
| 通过率 | 通过样本占比 |
| 平均分 | 样本评测平均分 |
| 失败样本数 | 未通过或高风险样本数量 |
| 创建时间 | 任务创建时间 |
| 完成时间 | 任务完成时间 |

点击任务后进入任务结果详情，展示样本级结果和报告入口。创建任务入口必须展示当前选中的 Dataset、样本数、目标 Agent、环境和版本。

Evaluation Job 详情：

- 任务摘要：Agent、版本、Dataset、状态、通过率、平均分、失败样本数、耗时。
- 指标分布：按评测指标展示平均分、低分样本数和风险分布。
- 失败样本：展示失败或高风险样本的输入、预期行为、实际输出、扣分原因和建议。
- Copilot 总结：解释本次评测的主要风险、是否建议发布、优先修复项和可生成的 Markdown 报告。

Copilot 总结必须基于当前评测任务的样本结果和指标分布。

Reports Tab 报告类型：

- 评测报告：总结一次 Evaluation Job 的通过率、指标分布、失败样本和优化建议。
- 异常诊断报告：总结某个 Run、告警或筛选范围内的异常原因和处理建议。
- 版本对比报告：对比两个 Agent 版本的质量、风险、成本和延迟。

周质量报告暂不作为 Reports Tab 第一版必做项，可在后续版本加入。

Evaluations 页 Copilot 快捷问题：

Datasets Tab：

- 哪些样本最容易失败？
- 根据失败 Run 生成测试样本。
- 这个 Dataset 覆盖够吗？

Evaluation Jobs Tab：

- 总结这次评测。
- 哪些指标拖后腿？
- 是否建议发布当前版本？

Reports Tab：

- 查看 Worker 自动生成的评测报告，或按当前评测任务一键重新生成报告摘要。
- 生成版本对比报告。
- 总结失败样本。

Copilot 快捷问题应根据当前 Tab、选中的 Dataset、Evaluation Job 或 Report 动态变化。

#### Agents Agent 管理页

页面目标：

- 管理已接入 Agent。
- 查看 Agent 版本、接入状态和健康情况。
- 提供 SDK 或 LangGraph callback 接入指引。
- 作为版本对比和运行排查入口。

列表字段：

| 字段 | 说明 |
|---|---|
| 名称 | Agent 名称 |
| 类型 | RAG 助手或业务流程 Agent |
| 状态 | active、inactive、error |
| 负责人 | Agent owner |
| 当前版本 | 当前默认或最近上报版本 |
| 环境 | demo、staging、production 等 |
| 接入方式 | SDK、LangGraph callback、middleware |
| 最近上报时间 | 最近一次 Trace 上报时间 |
| 最近运行时间 | 最近一次 Run 开始时间 |
| 成功率 | 当前时间范围内成功率 |
| 平均评测分 | 当前时间范围内平均分 |
| 高风险数 | 当前时间范围内高风险运行数量 |

列表应支持点击进入 Agent 详情页，查看版本、接入配置、运行趋势和最近异常。

Agent 详情页模块：

- 基本信息：名称、类型、负责人、环境、接入方式、状态、最近上报时间。
- 版本列表：版本号、模型、Prompt hash、配置摘要、创建时间、最近运行数、平均分和高风险数。
- 健康趋势：成功率、平均评测分、高风险运行数、平均延迟和估算成本趋势。
- 最近异常：最近告警、高风险 Run、失败原因和建议排查入口。

Agent 详情页应提供进入 Runs、Evaluations 和版本对比的快捷入口。

接入指引：

- RAG SDK 接入示例：展示如何在检索、生成、引用校验和评测前后上报 Span。
- LangGraph callback 接入示例：展示如何采集节点执行、状态流转、工具调用、审批检查点和错误。
- 接入指引应包含 API endpoint、认证方式、trace_id 传递方式和最小代码片段。
- 第一版以文档和页面代码片段为主，不做自动生成 SDK key 的复杂流程。

Agents 页 Copilot 快捷问题：

未选中 Agent 时：

- 哪些 Agent 最近没有上报？
- 哪些 Agent 风险最高？
- 哪些 Agent 成本最高或延迟最高？

选中 Agent 后：

- 这个 Agent 最近有没有正常上报？
- 接入是否正常，为什么没有数据？
- 这个 Agent 最近质量如何？
- 主要风险是什么？
- 哪个版本表现最好？
- 对比两个版本。
- 哪个版本适合发布？
- 生成版本质量摘要。

Copilot 回答需要基于 Agent 元数据、最近 Runs、评测结果和告警记录。

#### Alerts 告警页

页面目标：

- 集中展示异常事件。
- 查看告警触发证据。
- 管理内置告警规则和阈值。
- 跟踪告警处理状态。
- 让 Copilot 辅助分析异常原因和建议动作。

信息架构：

- Alerts Tab：展示已触发的异常告警事件。
- Rules Tab：展示和配置内置告警规则阈值。

第一版不做独立 Incidents 事故管理 Tab。

Alerts Tab 列表字段：

| 字段 | 说明 |
|---|---|
| 标题 | 告警标题 |
| 严重级别 | info、warning、critical |
| 状态 | open、acknowledged、resolved |
| 触发时间 | 告警创建时间 |
| Agent | 关联 Agent |
| Run | 关联 Run，支持跳转 Trace Detail |
| 规则类型 | failure_rate、hallucination_risk、tool_failure 等 |
| 证据摘要 | 触发条件和关键证据 |
| 负责人 | 可选负责人 |
| 建议动作 | 系统或 Copilot 给出的处理建议 |

点击告警后进入告警详情，展示触发规则、阈值、关联 Run、证据和处理记录。

Rules Tab 配置能力：

- 查看内置规则列表。
- 启用或禁用规则。
- 调整阈值。
- 调整时间窗口。
- 设置默认严重级别。

第一版不提供完整规则条件编辑器。规则类型固定，用户只能调整常用参数。

告警处理状态：

- open：告警已触发，尚未处理。
- acknowledged：用户已确认看到并开始处理。
- resolved：问题已处理或不再需要跟进。

第一版支持确认告警和标记解决。分配负责人、评论和处理时间线可在后续版本扩展。

Alerts 页 Copilot 快捷问题：

Alerts Tab：

- 这个告警为什么触发？
- 触发证据是什么？
- 影响哪些 Run？
- 应该先处理哪个告警？
- 如何修复？
- 是否可以标记解决？

Rules Tab：

- 这个阈值是否合理？
- 最近误报多吗？
- 建议怎么调整规则？

Copilot 回答需要基于告警记录、关联 Run、评测结果和规则配置。

#### Copilot 全屏诊断页

页面目标：

- 支持跨页面、跨 Agent 的深度诊断。
- 生成评测报告、异常诊断报告和版本对比报告。
- 总结评测结果和异常趋势。
- 准备半自动操作，并在用户确认后执行。

信息架构：

- 左侧：会话列表、Prompt Library、诊断范围筛选。
- 中间：Copilot 对话区，支持流式输出、引用证据和 Markdown 内容。
- 右侧：Evidence / Actions 面板，展示引用证据、关联 Run、评测结果、告警和待确认动作。

Copilot 全屏页不是普通聊天页，而是带上下文、证据和动作确认的诊断工作区。

诊断范围筛选：

- 按 Agent：全部 Agent、RAG 助手、业务流程 Agent、单个 Agent。
- 按时间范围：最近 24 小时、最近 7 天、最近 30 天、Demo 数据全量，并预留自定义时间。
- 按对象：Run、Evaluation Job、Alert、Agent Version。

筛选范围会作为 Copilot 查询数据和生成回答的上下文，并在回答中明确说明当前分析范围。

Prompt Library 分组：

异常诊断：

- 为什么失败率升高？
- 哪些高风险运行最值得优先排查？
- 哪个工具最近最容易失败？
- 延迟或成本异常来自哪里？

评测分析：

- 生成当前范围的评测报告。
- 哪些失败样本最典型？
- 哪些指标拖后腿？
- 当前版本是否建议发布？

优化建议：

- 给出 Prompt 优化建议。
- 给出检索优化建议。
- 给出工具调用优化建议。
- 建议如何调整告警规则。
- 根据失败样本生成回归测试用例。

证据引用展示：

- Copilot 回答中可以引用 Run、Span、Evaluation、Alert、Dataset Case 或 Report。
- 右侧 Evidence 面板同步展示当前回答引用的对象。
- 用户点击回答中的引用时，右侧 Evidence 面板高亮对应证据。
- 证据卡片需要展示对象类型、标题、关键摘要和跳转入口。

第一版不要求复杂的文内脚注系统，但必须能让用户从回答跳到证据来源。

Actions 面板可确认动作：

评测相关：

- 创建评测任务。
- 生成测试样本。
- 将失败 Run 加入 Dataset。

告警相关：

- 确认告警。
- 标记告警解决。
- 保存规则调整建议。

报告相关：

- 生成 Markdown 报告。
- 保存报告。

所有写操作都必须展示操作摘要、影响范围和确认按钮。用户确认前不得执行。

### 8.1 Trace 采集

- RAG 助手通过 SDK 手动埋点，记录检索、生成、引用、延迟、成本和错误。
- 业务流程 Agent 通过 LangGraph callback 记录节点执行、状态流转、工具调用、审批检查点和错误。
- FastAPI middleware 记录请求级元数据，例如 endpoint、status code、latency 和 correlation id。

### 8.2 自动评测

RAG 指标：

- Answer relevance：回答是否回应用户问题。
- Groundedness：回答是否由检索证据支撑。
- Citation coverage：关键结论是否有可用引用。
- Hallucination risk：是否存在无依据或高风险内容。

业务流程 Agent 指标：

- Task completion：任务是否完成到正确状态。
- Tool correctness：工具选择和参数是否合理。
- Step order：流程步骤是否符合业务顺序。
- Risk compliance：审批、权限和高风险动作规则是否被遵守。

所有评测输出：

- Overall score。
- Risk level。
- Status。
- Summary。
- Suggestions。

### 8.3 Dataset 管理

- 创建 RAG 或业务流程 Agent 测试集。
- 添加测试样本，包含输入、预期行为、标签和元数据。
- 针对指定 Agent 和版本运行评测任务。
- 查看通过率、指标分数、失败样本和优化建议。

### 8.4 告警

内置告警规则：

- 失败率升高。
- 高幻觉风险比例升高。
- 工具调用失败率升高。
- 延迟异常升高。
- 成本异常升高。
- 风险合规失败。
- RAG 引用缺失率升高。

用户可以启用或关闭规则，并调整常用阈值。

### 8.5 Copilot

Copilot 支持：

- 查询 Trace、评测、告警和版本数据。
- 诊断异常运行。
- 解释可能根因。
- 生成优化建议。
- 准备评测任务。
- 草拟告警规则。
- 生成 Markdown 报告。
- 基于失败案例生成回归测试用例建议。

写操作必须经过用户确认。

### 8.6 报告

支持 Markdown 报告：

- 周质量报告。
- 评测报告。
- 异常运行诊断报告。
- Agent 版本对比报告。
- 失败聚类总结。

## 9. 第一条垂直演示切片

第一条垂直切片使用“差旅 / 报销制度”的 RAG 幻觉风险案例。

当前实现备注：Demo seed 已包含该核心案例；后端读取接口已支持查询 Run、Trace Spans、Evidence 和 Evaluation；前端 Runs 页面已能呈现并切换 Trace Detail、Span 详情、Evidence、Evaluation 和 Raw JSON，并提供 `verify:runs` 自动化验证脚本。当前已新增 Trace Ingestion 第一段写入接口，支持通过 `X-AgentOps-Api-Key` 接收外部 Run + Spans，自动创建或复用 Agent / Agent Version，并按 `trace_id` 幂等更新 Run 与 Spans。Python SDK 已提供 `AgentOpsClient.from_env()`、`AgentOpsClient.trace()`、`trace.span()` 和 `AgentOpsLangGraphCallback`，可在 Trace 结束时同步上报，并在上报失败时默认不影响业务主流程；`scripts/verify_sdk_ingest.py` 可用 SDK 发起测试 Trace，并通过 Runs API 查询确认写入结果。当前已完成 Phase 4 评测与 Worker MVP：Trace 上报后触发 `run_evaluation_pipeline` 入队，Worker 可提取 Evidence、默认生成规则版 Evaluation，也可通过 `EVALUATOR_MODE=model_real` 接入真实 DeepSeek Run 级模型评测，回写 Run 风险摘要，并按启用规则生成基础 Alert；Datasets、Dataset Cases、Evaluation Jobs 和样本级结果 API 已可用，`evaluate_dataset_job` 可执行规则版 Dataset 回归评测，写入样本级结果和任务汇总，并自动保存关联 Evaluation Job 的 Markdown 评测报告；前端 Evaluations 页面创建评测任务时会明确展示当前数据集、目标 Agent 和版本，报告区域支持查看、下载 Worker 自动报告，也支持一键按当前任务重新生成报告摘要；`verify:evaluations` 验证脚本已落地。当前已新增 Copilot Run 诊断接口和 Runs 右侧 Copilot 面板，可返回诊断结论、证据引用、业务风险、优化建议和 pending 的“加入回归测试集”建议动作，并写入 Copilot 会话、消息与 action 记录；SSE 接口可基于已生成诊断输出 `message_delta`、`evidence_refs`、`action_created` 和 `done` 事件；用户确认后可幂等写入 Dataset Case，并将 action 更新为 executed。后端已拆分上下文构造、规则诊断、model diagnoser 和流程编排，`run-diagnosis` 支持 `rule`、`model_fake` 与 `model_real` 三种诊断器选择；`model_real` 使用 DeepSeek/OpenAI-compatible Chat Completions 客户端，并在缺少密钥、认证失败、限流、超时或非法 JSON 输出时返回明确错误，不会伪造诊断。当前 Phase 6 已完成 MVP：Dashboard、Agents、Alerts、Alert Rules 和 Reports API 已落地，前端 `/overview`、`/agents`、`/alerts` 已升级为真实页面，`/evaluations` 已补充 Reports 区域，并提供 `verify:overview`、`verify:agents`、`verify:alerts` 和 `verify:reports` 验证脚本。Phase 7 已完成第一版成品化收尾：`/copilot` 全屏诊断工作区、`GET /api/v1/copilot/sessions` 会话列表、部署指南、SDK 接入指南、Demo 演示脚本和 `verify:copilot` 验证脚本已落地。

场景：

- 用户询问上海出差住宿报销上限和所需凭证。
- 检索结果只返回了部分相关制度。
- 生成回答包含未被证据支持的金额，或遗漏关键限制。
- 自动评测标记高幻觉风险和较低 groundedness。
- Trace Detail 展示检索证据、生成回答、引用和模型裁判理由。
- Copilot 按四段式回答：
  - 诊断结论。
  - Trace 和评测证据。
  - 业务风险。
  - 优化动作。

## 10. UX 要求

- 主界面使用三栏工作台。
- 左侧 280px：导航、筛选、Agent 范围和保存视图。
- 中间自适应：指标、列表、Trace、评测和告警证据。
- 右侧 420px：常驻 Copilot 面板。
- 桌面优先，兼容平板。
- 浅色企业 SaaS 控制台风格。
- 高级、安静、克制、信息密度高。
- 动效服务于理解，包括行展开、Trace 聚焦、Copilot 流式输出、确认操作、加载态和空状态。

## 11. 非功能需求

- 支持 Docker Compose 一键部署。
- 不接入外部项目时，Demo 数据也能完整演示。
- 真实 Trace 接入可选。
- API 设计要支持未来 RBAC 和更多 Agent 类型。
- 数据模型既要支持聚合查询，也要保留完整证据。
- 文档使用中文，保持专业、清晰、适合开源展示。

## 12. 技术方向

- 前端：Next.js 14、React、TypeScript、Tailwind CSS、TanStack Query、lucide-react。
- 后端：FastAPI、SQLAlchemy 2.x、Alembic、Pydantic。
- 数据库：PostgreSQL，采用结构化字段 + JSONB 证据载荷。
- 后台任务：Celery + Redis。
- 模型使用：设计上区分评测模型和 Copilot 模型，MVP 中可以都指向 DeepSeek。
- 部署：Docker Compose，包括 frontend、backend、worker、postgres、redis 和 nginx。

## 13. 仓库结构

MVP 使用以下目录结构：

```text
agentops-copilot/
  frontend/
  backend/
  sdk/
  infra/
  docs/
  scripts/
  docker-compose.yml
  README.md
```

- `frontend/`：Next.js 控制台。
- `backend/`：FastAPI API 服务、Celery Worker、数据库模型和业务模块。
- `sdk/`：AgentOps Python SDK 和 LangGraph callback 接入代码。
- `infra/`：Docker、Nginx 和部署配置。
- `docs/`：中文公开文档。
- `scripts/`：初始化、Demo 数据和开发辅助脚本。

## 14. 开发里程碑

详细路线图见 [开发里程碑](roadmap.md)。

MVP 分为以下阶段：

1. 项目骨架与基础设施。
2. 数据模型、迁移与 Demo Seed。
3. Runs / Trace 垂直切片。
4. Trace Ingestion 与 SDK 接入。
5. 评测与 Worker。
6. Copilot 诊断闭环。
7. Overview、Agents、Alerts、Reports。
8. 测试、文档与演示打磨。

第一条演示链路优先级最高：Runs -> Trace Detail -> Evidence -> Evaluation -> Copilot 诊断 -> 加入回归测试集。

### 后端结构

后端采用基础层 + 业务模块：

```text
backend/
  app/
    main.py
    core/
    db/
    api/
    modules/
      agents/
      runs/
      evaluations/
      alerts/
      copilot/
      reports/
      dashboard/
    workers/
    shared/
  alembic/
  tests/
```

每个主要业务模块优先包含 `models.py`、`schemas.py`、`router.py`、`service.py` 和 `repository.py`。

### 前端结构

前端采用页面路由 + feature 模块：

```text
frontend/
  app/
    (dashboard)/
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
    ui/
    layout/
    charts/
    data-display/
  lib/
    api/
    types/
    utils/
  styles/
```

- `app/` 负责路由。
- `features/` 负责业务组件。
- `components/` 负责通用组件。
- `lib/api/` 负责 API client 和 TanStack Query hooks。

### API 风格

MVP 采用 REST API，并为 Copilot 提供 SSE 流式输出：

- 路由前缀：`/api/v1`。
- 查询使用 `GET`。
- 创建或触发动作使用 `POST`。
- 局部更新使用 `PATCH`。
- 列表接口统一支持分页、筛选和排序。
- Copilot 第一版支持 SSE 流式输出。

### Celery 任务设计

MVP 使用 Celery + Redis 承担后台任务。任务设计要求贴近真实生产落地：

- 长耗时任务不阻塞 API 请求。
- 评测、告警、报告生成等任务异步执行。
- 任务状态写入业务表，不能只依赖 Celery 自身状态。
- 任务需要支持重试、超时、幂等和结构化错误记录。

逻辑队列：

- `evaluation`：Run 级评测、Dataset 回归评测、证据提取。
- `alerts`：告警规则检测、失败聚类。
- `reports`：Markdown 报告生成。
- `maintenance`：Demo 数据、健康摘要刷新、超时任务清理。
- `default`：默认任务。

核心任务：

- `extract_run_evidence(run_id)`。
- `evaluate_run(run_id)`。
- `evaluate_dataset_job(job_id)`。
- `check_alert_rules(agent_id, run_id)`。
- `cluster_failures(scope)`。
- `generate_report(report_type, scope)`。
- `refresh_agent_health(agent_id)`。
- `seed_demo_data()`。

生产化约束：

- `evaluate_run`、`evaluate_dataset_job`、`generate_report` 等模型相关任务必须设置超时和重试。
- `evaluate_run` 按 `(run_id, evaluation_type)` 幂等更新结果。
- `extract_run_evidence` 可重建 `run_evidence`。
- `check_alert_rules` 需要避免同一窗口重复告警。
- 任务失败时写入业务失败状态和错误摘要。
- 所有任务记录结构化日志。

### SDK 设计

MVP 提供 Python SDK，用于把既有 RAG 助手和业务流程 Agent 接入 AgentOps Copilot。

SDK 目标：

- 接入简单。
- 对业务项目侵入低。
- 上报失败不影响业务 Agent。
- 支持 RAG 手动埋点和 LangGraph callback。
- 上报数据符合 `POST /api/v1/ingest/traces` 批量接口。

SDK 目录：

```text
sdk/
  python/
    agentops_client/
      client.py
      trace.py
      schemas.py
      langgraph_callback.py
      utils.py
```

RAG 接入：

- 使用 `AgentOpsClient` 初始化，或通过 `AgentOpsClient.from_env()` 从 `AGENTOPS_ENDPOINT`、`AGENTOPS_API_KEY`、`AGENTOPS_AGENT_NAME`、`AGENTOPS_AGENT_TYPE`、`AGENTOPS_AGENT_VERSION` 和 `AGENTOPS_ENVIRONMENT` 初始化。
- 使用 `trace()` 包住一次用户请求。
- 对意图识别、检索、生成、引用校验等步骤创建 Span。
- Trace 结束后批量上报 Run 和 Spans。

LangGraph 接入：

- 使用 `AgentOpsLangGraphCallback`。
- 第一版提供轻量显式方法适配层，在业务流程执行时调用 `start_run()`、`on_node_start()` / `on_node_end()`、`on_tool_start()` / `on_tool_end()`、`on_approval_start()` / `on_approval_end()` 和 `end_run()`。
- 采集工作流节点、工具调用、审批检查点和错误；更深的框架原生事件自动适配后续扩展。

SDK 生产化要求：

- 自动生成 `trace_id` 和 `span_id`，也支持外部传入。
- 自动记录开始时间、结束时间和耗时。
- 捕获异常并写入 `error_payload`。
- 上报超时默认 3 秒。
- 上报失败不影响业务主流程。
- 当前默认按字段名递归脱敏 Span 输入输出中的 `password`、`token`、`api_key`、`secret`、`authorization`，并支持通过客户端参数或环境变量扩展脱敏字段；单个字符串超过 8192 字符时默认截断并追加标记，也支持通过客户端参数或环境变量调整截断阈值。整包大小限制后续补齐。
- 支持固定 API Key 认证。
- 支持传入 Agent 版本、模型名称、Prompt hash 和配置摘要。

### 模型客户端与评测器设计

MVP 设计上区分 Evaluator Model 和 Copilot Model，部署时两者可以都指向 DeepSeek。

模型客户端：

- 位于 `backend/app/core/model_client.py`。
- 封装 OpenAI-compatible Chat Completions。
- 支持 DeepSeek。
- 支持超时、重试、错误分类。
- 返回统一 `ModelResponse`。
- 记录 token、耗时和成本估算。

评测器：

- RAG 评测器：评估 answer relevance、groundedness、citation coverage、hallucination risk。
- Workflow 评测器：评估 task completion、tool correctness、step order、risk compliance。
- Prompt 保存在 `backend/app/modules/evaluations/evaluators/prompts/`。
- Prompt 使用中文说明，输出字段使用英文 key。
- 评测输出必须是 JSON，并由后端严格校验。

生产化要求：

- 模型输出不合法时记录原始输出和错误类型。
- 评测分数必须在 0-100。
- 风险等级必须符合枚举。
- 模型不可用时，Run 和 Span 保存不受影响。
- Evaluation Job 失败时写入失败状态和错误摘要。
- Copilot 不得在模型失败时伪造诊断。

### Docker Compose 部署设计

MVP 使用 Docker Compose 一键部署，包含：

- `frontend`：Next.js 控制台。
- `backend`：FastAPI API 服务。
- `worker`：Celery Worker。
- `postgres`：PostgreSQL。
- `redis`：Celery broker。
- `nginx`：统一入口和反向代理。

部署要求：

- 演示环境只暴露 `nginx:80`。
- PostgreSQL 和 Redis 只在内部网络访问。
- 使用 `.env.example` 提供环境变量模板。
- `.env` 不进入 Git。
- 后端启动时自动执行数据库迁移，降低演示门槛。
- 支持健康检查：PostgreSQL、Redis、Backend、Frontend、Nginx。
- Nginx 需要支持 Copilot SSE 流式接口，关闭相关路径代理缓冲。
- Demo 数据通过显式 seed 脚本初始化，不默认清空用户数据。

关键环境变量：

- `DATABASE_URL`
- `REDIS_URL`
- `CELERY_BROKER_URL`
- `AGENTOPS_API_KEY`
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `DEMO_MODE`
- `MODEL_API_BASE`
- `MODEL_API_KEY`
- `EVALUATOR_MODE`
- `EVALUATOR_MODEL`
- `COPILOT_MODEL`
- `NEXT_PUBLIC_API_BASE`

### 测试策略

MVP 测试围绕核心链路展开：Trace 上报、数据落库、自动评测、告警生成、Copilot 诊断、Demo 演示。

测试分层：

- 后端单元测试。
- 后端 API 测试。
- Worker 任务测试。
- SDK 测试。
- 前端组件测试。
- 前端集成测试。
- Playwright E2E。
- Docker Compose 冒烟测试。
- Demo 数据完整性测试。

关键要求：

- 后端测试使用真实 PostgreSQL，不用 SQLite 替代 JSONB 行为。
- 模型相关单元测试使用 fake model client。
- 真实 DeepSeek 调用不进入默认 CI。
- SDK 上报失败不得影响业务主流程。
- Docker Compose 冒烟测试需要验证 frontend、backend、worker、postgres、redis、nginx 都可用。
- E2E 必须覆盖第一条 RAG 幻觉风险演示流。

第一条 E2E 主线：

1. 打开 Overview。
2. 进入 Runs。
3. 筛选 RAG 高风险运行。
4. 打开差旅报销高风险 Run。
5. 查看 Trace 时间线。
6. 查看 Evidence Tab 中的“650 元/天”无证据高亮。
7. 查看 Evaluation Tab 中的总分 62 和 high 风险。
8. 通过 Copilot 询问高风险原因。
9. 查看 Evidence 面板引用。
10. 确认“加入回归测试集”动作。
11. 在 Evaluations 页面确认 Dataset Case 已创建。

### Demo 数据设计

MVP 内置 Demo 数据，保证项目启动后可以完整演示。

Demo Agent：

- 企业知识库 RAG 助手：`rag`，版本 `v1`、`v2`。
- 企业业务流程 Agent：`workflow`，版本 `v1`、`v2`。

RAG Demo Runs：

- 上海差旅住宿报销金额幻觉，高风险，总分 62。
- 报销凭证要求回答正确。
- 年假规则检索弱但合理拒答。
- 交通报销引用错文档。
- IT 设备申请流程回答完整。
- 试用期社保问题回答不完整。

Workflow Demo Runs：

- 正常创建报价单并提交审批。
- 8 折报价跳过审批检查。
- CRM 客户信息更新成功。
- ERP 价格接口超时后重试成功。
- 报销流程缺少附件被拦截。
- LangGraph 状态流转异常。

Demo Datasets：

- 差旅报销高风险问答集。
- 企业制度 RAG 基础评测集。
- 报价审批流程评测集。
- 工具调用稳定性评测集。

Demo Evaluation Jobs：

- RAG v1 差旅报销回归评测。
- RAG v2 差旅报销回归评测。
- Workflow v1 报价审批评测。
- Workflow v2 报价审批评测。

Demo 数据要求：

- 只写入 `source=demo` 和 `environment=demo` 数据。
- seed 脚本可重复执行。
- 不默认清空真实数据。
- 支持 `--reset-demo` 只清理 Demo 数据。
- seed 后 Overview、Runs、Trace Detail、Evaluations、Alerts 和 Copilot 都有可展示数据。

### Runs / Trace API

第一版接口：

```text
GET /api/v1/runs
GET /api/v1/runs/{run_id}
GET /api/v1/runs/{run_id}/spans
GET /api/v1/runs/{run_id}/evidence
GET /api/v1/runs/{run_id}/evaluation
```

用于支撑 Runs 列表、Trace Detail、Evidence Tab 和 Evaluation Tab。

### Trace 上报 API

第一版提供批量上报接口：

```text
POST /api/v1/ingest/traces
```

该接口一次接收一个 Run 和多个 Spans，供 RAG SDK 和 LangGraph callback 使用。当前服务端接收后创建或更新 Agent、Agent Version、Run 和 Spans，并触发 Worker 自动评测 pipeline 入队；Worker 默认使用规则版评测逻辑生成 Evidence、Evaluation 和基础 Alert，也可在 `EVALUATOR_MODE=model_real` 时调用真实 DeepSeek 评测模型生成 Run 级 Evaluation。

上报认证使用固定 API Key：

```text
X-AgentOps-Api-Key: <api-key>
```

后端从 `.env` 中读取 `AGENTOPS_API_KEY`。第一版不做每个 Agent 独立 API Key。

### Evaluations API

第一版接口：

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

用于支撑 Dataset 管理、测试样本管理和评测任务执行。

从 Run 创建测试样本：

```text
POST /api/v1/datasets/{dataset_id}/cases:from-run
```

该接口根据 `run_id` 自动带入用户输入、当前回答、检索证据摘要、评测结果和风险标签，并允许前端提交用户编辑后的 expected behavior。

样本级评测结果：

```text
GET /api/v1/evaluation-jobs/{job_id}/case-results
```

用于分页展示样本级结果，支持筛选失败样本或高风险样本。

### Agents API

第一版接口：

```text
GET /api/v1/agents
GET /api/v1/agents/{agent_id}
GET /api/v1/agents/{agent_id}/versions
GET /api/v1/agents/{agent_id}/health
```

用于支撑 Agent 列表、Agent 详情、版本列表和健康摘要。

Agent 创建策略：

- 第一版通过 Trace 上报自动创建 Agent。
- 上报接口根据 `agent_name`、`agent_type` 和 `environment` 创建或更新 Agent。
- 上报接口根据 `agent_version`、`model_name`、`prompt_hash` 和配置摘要创建或更新 Agent Version。
- UI 第一版不提供手动创建 Agent 的必做流程。

### Alerts API

第一版接口：

```text
GET   /api/v1/alerts
GET   /api/v1/alerts/{alert_id}
PATCH /api/v1/alerts/{alert_id}

GET   /api/v1/alert-rules
PATCH /api/v1/alert-rules/{rule_id}
```

用于支撑告警列表、告警详情、确认告警、标记解决、查看规则和调整规则阈值。

### Copilot API

第一版接口：

```text
GET  /api/v1/copilot/sessions
POST /api/v1/copilot/run-diagnosis
GET  /api/v1/copilot/sessions/{session_id}/messages
POST /api/v1/copilot/sessions/{session_id}/messages:stream
POST /api/v1/copilot/actions/add-to-regression-dataset:confirm
```

`messages:stream` 使用 SSE 返回 Copilot 流式内容、证据引用和待确认动作。

`actions/add-to-regression-dataset:confirm` 用于在用户确认后将 Run 加入 Dataset。创建评测任务、保存报告和确认告警等动作沿用相同的确认式 action 边界，可在后续生产化增强中扩展。

Copilot 上下文传递：

- 前端在创建会话或发送消息时显式传递 `scope`。
- `scope` 可包含 page、agent_id、run_id、evaluation_job_id、alert_id、agent_version_id、time_range、selected_object_type 和 selected_object_id。
- Copilot 必须基于 `scope` 查询数据，并在回答中说明当前分析范围。

### Reports API

第一版接口：

```text
GET  /api/v1/reports
GET  /api/v1/reports/{report_id}
POST /api/v1/reports
```

用于支撑报告列表、报告详情和保存 Copilot 或 Worker 生成的 Markdown 报告。第一版不提供删除报告接口。

### Dashboard API

第一版接口：

```text
GET /api/v1/dashboard/overview
```

返回结构包含：

- `metrics`：8 个核心指标。
- `trends`：健康趋势图数据。
- `rankings`：Agent 风险排行。
- `recent_issues`：最近异常与待处理事项。

接口支持时间范围、Agent 类型和单个 Agent 筛选，并预留自定义 `start_time` 和 `end_time`。

## 15. 当前维护口径（2026-05-17）

- 真实接入视图关闭演示功能后，只展示真实 Agent、真实 Run 和真实指标；演示功能开启后，Demo 数据与真实数据并存。
- 平均分必须来自 Evaluation。没有 Evaluation 时显示“未评估”，不得用 0 分替代未知状态。
- 运行诊断报告依赖 Run、Span、Evidence 和 Evaluation；缺少 Evaluation 时应给出清晰降级说明。
- Agent Version 来自业务 Agent 上报的 `agent_version`。平台负责归档、展示和对比，不负责替业务 Agent 自动发布新版本。
- Token 和成本优先由业务 Agent 上报；平台可以汇总 Span metadata 中的 token 和 estimated_cost，但应保留估算口径说明。
- UI 中所有高风险为 0 的状态应表达为“无高风险运行”或同等中性文案。
