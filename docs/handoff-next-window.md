# 新窗口交接提示词

本文档用于把当前 AgentOps Copilot 与两个真实 Agent 的接入状态交给新的协作窗口。请保持中文沟通、公开文档专业开源口吻，并按“小步验证、不要破坏原业务”的方式推进。

## 当前项目路径

- AgentOps Copilot：`D:\03_Work\04_NewWorks\我的AI新工作\agentops-copilot`
- Enterprise RAG Assistant：`D:\03_Work\04_NewWorks\我的AI新工作\enterprise-rag-assistant`
- 企业采购申请与审批 Agent：`D:\03_Work\04_NewWorks\我的AI新工作\enterprise-workflow-agent`
- AgentOps 本地入口：`http://localhost`
- AgentOps API 基础地址：`http://localhost/api/v1`
- Trace Ingestion API：`POST http://localhost/api/v1/ingest/traces`

## 当前真实接入状态

| Agent | 类型 | 环境 | 版本 | 接入方式 | 当前状态 |
|---|---|---|---|---|---|
| Enterprise RAG Assistant | rag | dev | v1 | http | 已完成 Trace、Span、Token、成本、Evaluation 和页面验证 |
| 企业采购申请与审批 Agent | workflow | dev | v1 | http | 已完成 Trace、Span、审批节点、Token、成本、Evaluation 和页面验证 |

真实接入视图关闭演示功能后，只显示上述两个真实 Agent；打开演示功能后，Demo 和真实 Agent 同时展示。

## 关键口径

- 平均分来自 Evaluation。没有 Evaluation 时显示“未评估”，不是 0 分。
- 运行诊断报告依赖 Run、Span、Evidence 和 Evaluation；缺少 Evaluation 时应给出友好降级。
- `agent_version` 来自业务 Agent 上报，平台负责归档和展示，不替业务侧自动发布版本。
- Agent 升级、Prompt 变更、模型变更、工具配置或规则变更后，应同步更新 `agent_version` 或 `prompt_hash`。
- 高风险数为 0 时显示“无高风险运行”，使用中性表达，不使用绿色 `高风险 0`。
- 高风险次数需要结合总运行数看占比和集中度；诊断助手回答这类问题时应给出管理员式判断和下一步处理入口，而不是只复述指标。
- 告警不是高风险本身。告警是规则触发后的处理事项；待处理告警表示 `status=open`，紧急告警表示 `severity=critical`。
- 告警规则在 `/alerts` 页面“规则阈值”区域查看；当前修改入口是 `PATCH /api/v1/alert-rules/{rule_id}`，可调整 `enabled`、`thresholds`、`window_minutes` 和 `severity`。
- 真实接入视图中“启用规则”为 0 表示当前真实范围暂无生效规则，不代表 Trace 接入或 Evaluation 失效。
- RAG 诊断关注 retrieval、citation、evidence 和 generation；Workflow 诊断关注 workflow_node、tool_call、approval、checkpoint 和规则校验。
- Token 和成本优先由业务 Agent 上报；如只有分步骤数据，可写入 Span metadata，由平台汇总。
- 上报失败不能影响业务主流程，敏感字段必须脱敏，超长文本必须截断。

## 后续优化重点

1. 增加页面或维护 API，用于对历史未评估 Run 批量补评。
2. 完善 Workflow 专用评测规则，减少 RAG 专用术语对 Workflow 诊断的干扰。
3. 引入正式模型价格表，按模型、输入 token、输出 token 和单价版本计算成本。
4. 增强 Agent Version 对比，展示启用时间、Prompt 指纹、配置摘要和质量变化趋势。
5. 继续检查所有页面文案，确保状态含义明确、空态可理解、交互说明统一。
6. 保持右侧诊断助手的自由对话和流式输出体验，并确保回答依据当前系统数据。
7. 为告警规则补可视化编辑表单，避免管理员必须通过 API 调整阈值。

## 建议验证命令

```bash
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
docker compose up -d --build backend worker frontend nginx
npm.cmd --prefix frontend run verify:overview
npm.cmd --prefix frontend run verify:agents
npm.cmd --prefix frontend run verify:runs
npm.cmd --prefix frontend run verify:evaluations
npm.cmd --prefix frontend run verify:alerts
npm.cmd --prefix frontend run verify:copilot
npm.cmd --prefix frontend run verify:demo-mode
docker compose exec -T backend ruff check app tests
docker compose exec -T -e MODEL_API_KEY= -e EVALUATOR_MODE=rule -e COPILOT_DIAGNOSER=rule backend pytest -q
运行公开敏感词检查，范围覆盖 README.md、docs、frontend、backend、scripts、sdk、infra、docker-compose.yml 和 .env.example
git diff --check
```

如果重建后 `http://localhost` 出现 502，可执行：

```bash
docker compose restart nginx
```

## 可直接复制给新窗口的提示词

```text
请全程中文沟通。你接手的是 AgentOps Copilot 与两个真实 Agent 项目的本地接入优化工作，路径如下：

AgentOps Copilot：D:\03_Work\04_NewWorks\我的AI新工作\agentops-copilot
Enterprise RAG Assistant：D:\03_Work\04_NewWorks\我的AI新工作\enterprise-rag-assistant
企业采购申请与审批 Agent：D:\03_Work\04_NewWorks\我的AI新工作\enterprise-workflow-agent

当前 AgentOps 本地入口为 http://localhost，API 基础地址为 http://localhost/api/v1，Trace Ingestion API 为 POST /api/v1/ingest/traces。

当前确认的两个真实 Agent：
1. Enterprise RAG Assistant：agent_type=rag，environment=dev，integration_type=http，agent_version=v1。已完成 Trace、request/embedding/retrieval/generation Span、Token、成本、Evaluation 和页面验证。
2. 企业采购申请与审批 Agent：agent_type=workflow，environment=dev，integration_type=http，agent_version=v1。已完成 Trace、request/workflow_node/tool_call/approval/generation Span、Token、成本、Evaluation 和页面验证。

请保持公开代码和文档的中文专业开源口吻，不写入真实密钥或私有背景内容。不要提交 task_plan.md、findings.md、progress.md 或 .private/。

当前平台口径：
- 平均分来自 Evaluation；没有 Evaluation 时显示“未评估”，不是 0 分。
- 运行诊断报告依赖 Run、Span、Evidence 和 Evaluation；缺少 Evaluation 时给出友好降级。
- agent_version 来自业务 Agent 上报，平台只负责归档、展示和对比；Agent 升级、Prompt/模型/工具/规则变更后，应由业务侧上报新版本或 prompt_hash。
- 高风险为 0 时显示“无高风险运行”，使用中性表达，不显示绿色“高风险 0”。
- 高风险次数需要结合总运行数看占比和集中度；诊断助手回答这类问题时应像 Agent 管理员一样说明是否需要处理、下一步去哪里看。
- 告警不是高风险本身，而是规则触发后的处理事项；待处理告警表示 status=open，紧急告警表示 severity=critical。
- 告警规则在 /alerts 页面“规则阈值”区域查看；当前修改入口是 PATCH /api/v1/alert-rules/{rule_id}，可调整 enabled、thresholds、window_minutes 和 severity。真实接入视图中“启用规则”为 0 表示当前真实范围暂无生效规则。
- RAG 诊断关注 retrieval、citation、evidence、generation；Workflow 诊断关注 workflow_node、tool_call、approval、checkpoint、规则校验。
- Token 和成本优先由业务 Agent 上报；如只有 Span 级数据，可从 Span metadata 汇总。
- AgentOps 上报失败不得影响业务主流程；敏感字段必须脱敏，超长文本必须截断。

后续优先优化：
1. 给历史未评估 Run 增加可重复的补评入口。
2. 完善 Workflow 专用评测和诊断文案。
3. 引入正式模型价格表，按模型和 token 计算成本。
4. 增强 Agent Version 对比逻辑和说明。
5. 继续检查所有页面，让状态、空态、悬停说明和诊断助手回答都清楚一致。
6. 为告警规则补可视化编辑表单。

改动后至少运行：npm.cmd --prefix frontend run typecheck、npm.cmd --prefix frontend run build、相关 verify 脚本、docker compose exec -T backend ruff check app tests、docker compose exec -T -e MODEL_API_KEY= -e EVALUATOR_MODE=rule -e COPILOT_DIAGNOSER=rule backend pytest -q、公开敏感词检查和 git diff --check。
```
