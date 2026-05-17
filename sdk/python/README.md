# AgentOps Copilot Python SDK

Python SDK 用于把 RAG 助手和业务流程 Agent 的运行 Trace 上报到 AgentOps Copilot。

当前已完成第一段手动埋点能力：

- `AgentOpsClient`
- `trace()` 和 `span()` 上下文管理
- Trace 结束时批量上报一个 Run 和多个 Spans
- Span 自动记录开始、结束、耗时、状态和异常信息
- 上报失败默认不影响业务主流程
- `AgentOpsClient.from_env()` 可从标准环境变量初始化客户端
- `AgentOpsLangGraphCallback` 可记录 Workflow Agent 的节点、工具调用和审批检查点
- Span `input_payload` / `output_payload` 默认递归脱敏 `password`、`token`、`api_key`、`secret`、`authorization`
- Span `input_payload` / `output_payload` 中超过 8192 字符的单个字符串会默认截断，并追加 `...[truncated]` 标记
- 脱敏字段和单字段截断长度可通过客户端参数或环境变量配置
- 可配合仓库根目录的 `scripts/verify_sdk_ingest.py` 验证 SDK -> Ingestion -> Runs 查询链路；`AGENTOPS_VERIFY_USE_FROM_ENV=true` 模式可覆盖 `from_env()`、脱敏和截断配置

## 快速示例

```python
from agentops_client import AgentOpsClient

agentops = AgentOpsClient(
    endpoint="http://localhost/api/v1/ingest/traces",
    api_key="change-me",
    agent_name="企业知识库 RAG 助手",
    agent_type="rag",
    agent_version="v1",
    environment="demo",
    model_name="deepseek-chat",
)

with agentops.trace(user_input="员工去上海出差需要哪些住宿报销凭证？") as trace:
    with trace.span(span_type="retrieval", name="vector_search") as span:
        span.set_input({"query": "上海 差旅 住宿 报销 凭证"})
        span.set_output({"doc_count": 3})

    with trace.span(span_type="generation", name="answer_generation") as span:
        span.set_output({"answer": "需要酒店发票和出差审批单。"})
```

## LangGraph / Workflow 示例

第一段 callback 提供轻量方法，用于在 Workflow Agent 执行过程中记录节点、工具调用和审批检查点。它不吞业务异常；如果某一步失败，调用方仍应按业务逻辑继续抛出或处理异常。

```python
from agentops_client import AgentOpsClient, AgentOpsLangGraphCallback

agentops = AgentOpsClient.from_env()
callback = AgentOpsLangGraphCallback(
    client=agentops,
    user_input="帮我给 A 客户生成 8 折报价并提交审批",
    metadata={"workflow": "quote_approval"},
)

callback.start_run()
try:
    callback.on_node_start("parse_task", input_payload={"request": "8 折报价"})
    callback.on_node_end("parse_task", output_payload={"intent": "create_quote"})

    callback.on_tool_start("create_quote", input_payload={"discount": 0.8})
    callback.on_tool_end("create_quote", output_payload={"quote_id": "quote-001"})

    callback.on_approval_start("discount_approval", input_payload={"threshold": 0.85})
    callback.on_approval_end("discount_approval", output_payload={"required": True})
except Exception as exc:
    callback.on_tool_error("create_quote", exc)
    callback.end_run(exc)
    raise
else:
    callback.end_run()
```

上报时会生成 `workflow_node`、`tool_call` 和 `approval` Span，并复用 SDK 的脱敏、截断和失败上报策略。

也可以使用环境变量初始化：

```bash
export AGENTOPS_ENDPOINT=http://localhost/api/v1/ingest/traces
export AGENTOPS_API_KEY=change-me
export AGENTOPS_AGENT_NAME=企业知识库 RAG 助手
export AGENTOPS_AGENT_TYPE=rag
export AGENTOPS_AGENT_VERSION=v1
export AGENTOPS_ENVIRONMENT=demo
export AGENTOPS_REDACT_KEYS=password,token,api_key,secret,authorization,customer_id
export AGENTOPS_MAX_STRING_LENGTH=4096
```

```python
from agentops_client import AgentOpsClient

agentops = AgentOpsClient.from_env()
```

`AGENTOPS_ENDPOINT`、`AGENTOPS_API_KEY`、`AGENTOPS_AGENT_NAME` 和 `AGENTOPS_AGENT_TYPE` 为必填项；缺失时 SDK 会抛出包含缺失变量名的 `ValueError`。`AGENTOPS_AGENT_VERSION` 和 `AGENTOPS_ENVIRONMENT` 未配置时分别使用 `unknown` 和 `default`。`AGENTOPS_REDACT_KEYS` 和 `AGENTOPS_MAX_STRING_LENGTH` 为可选项，用于覆盖默认脱敏字段和单字段截断长度。

默认脱敏只基于字段名处理，不会修改调用方传入的原始对象：

```python
with agentops.trace(user_input="调用内部接口") as trace:
    with trace.span(
        span_type="tool_call",
        name="private_api",
        input_payload={"password": "plain-text", "headers": {"Authorization": "Bearer token"}},
    ):
        pass
```

上报 payload 中对应字段会变为 `***`。

脱敏字段也可以在初始化时配置：

```python
agentops = AgentOpsClient(
    endpoint="http://localhost/api/v1/ingest/traces",
    api_key="change-me",
    agent_name="企业知识库 RAG 助手",
    agent_type="rag",
    redact_keys={"customer_id", "session_cookie"},
)
```

默认载荷截断会递归处理字典和列表中的字符串，适合避免把超长检索片段、Prompt 或工具响应完整写入 Trace：

```python
with agentops.trace(user_input="总结长文档") as trace:
    with trace.span(
        span_type="retrieval",
        name="vector_search",
        output_payload={"content": "A" * 9000},
    ):
        pass
```

上报 payload 中 `content` 字段会被截断到 8192 字符，并以 `...[truncated]` 结尾。

截断长度也可以在初始化时配置：

```python
agentops = AgentOpsClient(
    endpoint="http://localhost/api/v1/ingest/traces",
    api_key="change-me",
    agent_name="企业知识库 RAG 助手",
    agent_type="rag",
    max_string_length=4096,
)
```

## 当前边界

- 当前 SDK 使用同步上报，适合开发、演示和轻量接入。
- `raise_report_errors=False` 为默认值，上报失败会记录到 `client.last_error`，但不会打断业务流程。
- 当前脱敏和单字段截断支持基础配置；整包大小限制和批量缓冲会在后续阶段补齐。
- 当前 LangGraph callback 为第一段轻量适配层，覆盖节点、工具调用和审批检查点 Span；更深的真实框架事件自动适配可继续扩展。

后续阶段会继续实现：

- 整包大小限制与批量缓冲

## 接入口径补充（2026-05-17）

- `AGENTOPS_AGENT_VERSION` 是业务 Agent 自己上报的版本。模型、Prompt、工具配置或规则配置变更后，建议同步调整版本或 `prompt_hash`。
- Run 级 `total_tokens` 和 `estimated_cost` 可直接上报；如果只能在步骤内统计，可写入 Span metadata，由平台汇总展示。
- 成本字段统一为美元估算值。生产环境建议保留模型名、输入 token、输出 token 和单价版本，便于审计和复算。
- Trace 上报成功不等于评测完成。Worker 生成 Evaluation 后，控制台才会显示平均分、风险等级和运行诊断报告。
