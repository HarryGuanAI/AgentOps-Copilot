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

### 1. Overview

打开 `/overview`。

讲解要点：

- 总运行次数、成功率、平均评测分、高风险运行数等 8 个指标。
- 风险趋势和 Agent 风险排行。
- 最近异常中可以看到 RAG 高幻觉风险和金额类回答缺少引用。

### 2. Runs 与 Trace Detail

打开 `/runs`，定位高风险 RAG Run。

讲解要点：

- Run 列表可按 Agent 类型、风险等级和关键词筛选。
- 核心 Run 的 overall score 为 62，risk level 为 high。
- Trace Detail 包含 6 个 Span：请求、意图识别、检索、生成、引用校验和自动评测。

切到 Evidence：

- 展示 retrieved docs。
- 展示 citation mapping。
- 高亮 unsupported claim：`650 元/天`。

切到 Evaluation：

- `groundedness=45`。
- `citation_coverage=50`。
- `hallucination_risk=88`。
- `overall_score=62`。

### 3. Runs 右侧 Copilot

在 Runs 页面右侧点击“这次运行为什么高风险？”。

讲解要点：

- Copilot 基于当前 Run、Evidence 和 Evaluation 输出诊断。
- 结论指出 `650 元` 缺少证据支持。
- 业务风险说明错误金额可能影响费用审核。
- 优化建议覆盖检索、Prompt、引用校验和回归测试。

点击“加入回归测试集”。

讲解要点：

- 写操作需要用户确认。
- 确认后 action 状态变为 executed。
- Dataset Case 以 `source_run_id` 幂等写入。

### 4. Evaluations 与 Reports

打开 `/evaluations`。

讲解要点：

- Datasets 展示差旅报销高风险问答集。
- Evaluation Jobs 展示 RAG v1 / v2 回归评测结果。
- 样本级结果说明失败样本、分数和风险等级。
- Reports 区域展示 Markdown 报告，包括评测报告、异常诊断报告和版本对比报告。

### 5. Alerts

打开 `/alerts`。

讲解要点：

- 告警队列展示高幻觉风险、金额类回答缺少引用等事件。
- 告警可确认和标记解决。
- Alert Rules 可以调整阈值、时间窗口和默认严重级别。

### 6. Agents

打开 `/agents`。

讲解要点：

- 展示 RAG 与 Workflow 两类 Agent。
- 展示当前版本、接入方式、健康摘要和版本列表。
- 可以看到 RAG v2 相比 v1 质量更稳定。

### 7. Copilot 全屏页

打开 `/copilot`。

讲解要点：

- 左侧是历史诊断会话和 Prompt Library。
- 中间是 Copilot 对话区。
- 右侧 Evidence / Actions 展示证据引用和待确认动作。
- 安全边界：Copilot 不会静默修改 Agent 配置或关闭告警。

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
