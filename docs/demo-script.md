# Demo 演示脚本

本文档用于演示 AgentOps Copilot 第一版 MVP。推荐演示时间为 8 到 12 分钟。

## 演示准备

启动服务：

```bash
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose exec backend python scripts/seed_demo_data.py --reset-demo
```

打开控制台：

```text
http://localhost
```

左侧“演示功能开关”默认关闭，适合查看真实接入 Agent。演示 Demo 前点击“打开演示功能”，此时页面会同时展示 Demo 数据和真实接入 Agent。

核心问题：

```text
员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？
```

错误回答：

```text
上海属于一线城市，住宿费每天最高可报销 650 元。
```

演示重点：检索证据没有上海住宿上限，系统应识别该金额缺少证据支持。

## 演示流程

### 1. 总览

打开 `/overview`。

讲解要点：

- 左侧演示功能开关支持在“真实接入配置”和“Demo + 真实接入”之间切换。
- 总运行次数、成功率、平均评测分、高风险运行数等 8 个指标。
- 指标卡片、风险趋势和 Agent 风险排行支持悬停查看含义。
- 风险趋势进度条表示该风险等级运行次数占最高分组运行次数的比例，不表示平均分；每行会同时展示次数、百分比和独立平均分标签。
- 最近异常中可以看到 RAG 高幻觉风险和金额类回答缺少引用，事项会区分“需要处理”和“仅供观察”，点击后可进入对应运行或告警页面。
- 右侧诊断助手支持围绕系统状态连续对话，侧栏可拖动调整宽度；可清空当前对话，输入框支持 Enter 发送、Shift+Enter 换行。

### 2. 运行追踪与运行详情

打开 `/runs`，定位高风险 RAG 运行。

讲解要点：

- 运行列表可按 Agent 类型、风险等级和关键词筛选。
- 核心运行的总分为 62，风险等级为高风险。
- 运行详情包含 6 个步骤：请求、意图识别、检索、生成、引用校验和自动评测。

切到“证据与引用”：

- 展示检索证据。
- 展示引用映射。
- 高亮无证据结论：`650 元/天`。

切到“评测结果”：

- `groundedness=45`。
- `citation_coverage=50`。
- `hallucination_risk=88`。
- `overall_score=62`。

### 3. 运行追踪右侧诊断助手

在运行追踪页面右侧点击“这次运行为什么高风险？”。

讲解要点：

- 诊断助手基于当前运行、证据引用和评测结果输出诊断。
- 结论指出 `650 元` 缺少证据支持。
- 业务风险说明错误金额可能影响费用审核。
- 优化建议覆盖检索、Prompt、引用校验和回归测试。

点击“加入回归测试集”。

讲解要点：

- 写操作需要用户确认。
- 确认后动作状态变为已执行。
- Dataset Case 以 `source_run_id` 幂等写入。

### 4. 评测中心与报告

打开 `/evaluations`。

讲解要点：

- 数据集展示差旅报销高风险问答集。
- 评测任务展示 RAG v1 / v2 回归评测结果。
- 样本级结果说明失败样本、分数和风险等级。
- 报告区域展示 Markdown 报告，包括评测报告、异常诊断报告和版本对比报告。
- 右侧诊断助手会切换为评测上下文快捷问题，例如总结评测任务、定位失败样本和判断是否建议发布。

### 5. 告警中心

打开 `/alerts`。

讲解要点：

- 告警队列展示高幻觉风险、金额类回答缺少引用等事件。
- 告警可确认和标记解决。
- 告警规则可以调整阈值、时间窗口和默认严重级别。
- 右侧诊断助手会切换为告警上下文快捷问题，辅助解释触发原因、处理优先级和处置步骤。

### 6. Agent 管理

打开 `/agents`。

讲解要点：

- 展示 RAG 与业务流程两类 Agent。
- 展示当前版本、接入方式、健康摘要和版本列表。
- 可以看到 RAG v2 相比 v1 质量更稳定。

### 7. 诊断助手全屏页

打开 `/copilot`。

讲解要点：

- 左侧是历史诊断会话和提示词库。
- 中间是诊断助手对话区。
- 右侧“证据与动作”展示证据引用和待确认动作。
- 安全边界：诊断助手不会静默修改 Agent 配置或关闭告警。

## 自动化验证

演示前可运行：

```bash
npm --prefix frontend run verify:runs
npm --prefix frontend run verify:evaluations
npm --prefix frontend run verify:alerts
npm --prefix frontend run verify:overview
npm --prefix frontend run verify:agents
npm --prefix frontend run verify:reports
npm --prefix frontend run verify:copilot
npm --prefix frontend run verify:demo-mode
```

后端与 SDK 验证：

```bash
docker compose exec backend pytest
docker compose exec backend ruff check app tests
cd sdk/python
python -m pytest
```

## 演示结论

AgentOps Copilot 第一版展示了一条完整闭环：

```text
Trace 采集 -> 证据还原 -> 自动评测 -> 告警发现 -> Copilot 诊断 -> 用户确认动作 -> 回归测试沉淀 -> 报告查看
```

这条链路说明平台不是单纯日志系统，而是围绕 Agent 质量治理构建的可观测、可评测、可诊断工作台。

## 真实接入演示补充（2026-05-17）

- 演示开始时先确认左侧“演示功能开关”。关闭时只看真实接入数据，打开时 Demo 与真实 Agent 并存。
- 总览页的平均分来自 Evaluation。若显示“未评估”，说明当前筛选范围内没有可用评测结果，而不是 0 分。
- Agent 风险排行中“无高风险运行”表示当前范围内没有 `risk_level=high` 的运行；若存在高风险运行，才显示高风险数量和对应强调色。
- Agent 管理页的“版本列表”展示业务 Agent 上报的版本。版本卡片用于说明当前启用版本、模型名、Prompt 指纹和发布说明。
- 右侧诊断助手可以连续追问当前页面的指标、Agent、运行和告警；运行级诊断报告需要该 Run 已生成 Evaluation。
