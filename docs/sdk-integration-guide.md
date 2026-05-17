# SDK 接入指南

本文档说明如何使用 AgentOps Copilot Python SDK 接入 RAG 助手或 LangGraph Workflow Agent。

## 安装方式

当前 SDK 位于仓库内：

```text
sdk/python
```

在本地项目中调试时，可以将该目录加入 `PYTHONPATH`，或以本地包方式安装：

```bash
pip install -e sdk/python
```

## 环境变量初始化

推荐在应用环境中配置：

```bash
AGENTOPS_ENDPOINT=http://localhost/api/v1/ingest/traces
AGENTOPS_API_KEY=change-me
AGENTOPS_AGENT_NAME="企业知识库 RAG 助手"
AGENTOPS_AGENT_TYPE=rag
AGENTOPS_AGENT_VERSION=v1
AGENTOPS_ENVIRONMENT=demo
```

代码中通过 `from_env()` 初始化：

```python
from agentops_client import AgentOpsClient

client = AgentOpsClient.from_env()
```

缺少必填变量时，SDK 会抛出包含变量名的清晰错误，便于接入排查。

## RAG 手动埋点

```python
from agentops_client import AgentOpsClient

client = AgentOpsClient.from_env()

with client.trace(user_input="员工去上海出差，住宿费每天最多能报销多少钱？") as trace:
    with trace.span("retrieval", name="policy_search") as span:
        span.set_input({"query": "上海 出差 住宿 报销 上限"})
        span.set_output({"documents": ["差旅报销制度第 3.2 节", "费用报销操作手册第 2.4 节"]})

    with trace.span("generation", name="answer_generation") as span:
        span.set_input({"prompt": "基于检索证据回答用户问题"})
        span.set_output({"answer": "未检索到上海住宿上限，应查看制度原文或人工确认。"})
```

Trace 上下文退出时，SDK 会同步上报一个 Run 和多个 Spans。上报失败默认不会影响业务主流程，错误会记录在 `client.last_error`。

## LangGraph Callback

SDK 提供 `AgentOpsLangGraphCallback`，用于记录 Workflow Agent 的节点、工具调用和审批检查点。

```python
from agentops_client import AgentOpsClient
from agentops_client.langgraph import AgentOpsLangGraphCallback

client = AgentOpsClient.from_env()
callback = AgentOpsLangGraphCallback(client)
```

当前 callback 是轻量适配层，覆盖常见节点、工具调用和审批检查点事件；更深的框架原生事件适配可在生产化阶段继续扩展。

## 脱敏和截断

SDK 默认递归脱敏以下字段：

```text
password, token, api_key, secret, authorization
```

可通过环境变量扩展：

```bash
AGENTOPS_REDACT_KEYS=password,token,api_key,secret,authorization,customer_id
AGENTOPS_MAX_STRING_LENGTH=4096
```

也可以通过构造参数配置：

```python
client = AgentOpsClient.from_env(
    redact_keys={"password", "token", "customer_id"},
    max_string_length=4096,
)
```

单个字符串超过阈值时会被截断并追加 `...[truncated]`。

## 接入验证

启动 AgentOps Copilot 后，运行：

```bash
python scripts/verify_sdk_ingest.py
```

验证内容包括：

- SDK 创建测试 Trace。
- Ingestion API 写入 Run 和 Spans。
- Runs API 可以查询到该 Trace。

验证 `from_env()`、脱敏和截断配置：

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

## 运行结果查看

上报成功后可在控制台查看：

- `/runs`：运行列表与 Trace Detail。
- `/agents`：Agent 接入状态和健康摘要。
- `/overview`：总体运行指标和最近异常。
- `/copilot`：诊断会话和证据引用。

## 当前边界

第一版 SDK 以同步上报和清晰失败降级为主。批量缓冲、整包大小限制、异步后台上报和更细粒度采样策略属于后续生产化增强。

## 版本、Token 和成本口径

- `AGENTOPS_AGENT_VERSION` 表示业务 Agent 自己声明的版本。模型、Prompt、工具配置、审批规则或检索策略发生会影响运行质量的变更时，建议业务侧同步升级该值。
- `prompt_hash` 可放入 Run 或 Agent Version 相关 metadata，用于区分同一版本下的 Prompt 或配置变体。
- Run 级 `total_tokens` 和 `estimated_cost` 优先由业务系统直接上报；如果只能在分步骤中拿到 token 或成本，可写入 `generation`、`tool_call` 等 Span 的 `metadata`，平台会尽量汇总。
- 成本单位统一使用美元估算值。接入方应在 metadata 中保留模型名、输入 token、输出 token、单价版本等可审计字段，便于后续替换为正式计费表。
- Trace 上报成功后，Worker 会异步生成 Evaluation。没有 Evaluation 时控制台显示“未评估”，不影响 Run、Span、Token 和成本查看。
- 运行诊断报告依赖 Evaluation；如果历史 Run 没有评测结果，可通过维护脚本或重新触发评测补齐后再生成诊断报告。
