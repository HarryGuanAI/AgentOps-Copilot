# AgentOps Copilot Python SDK

Python SDK 用于把 RAG 助手和业务流程 Agent 的运行 Trace 上报到 AgentOps Copilot。

当前已完成第一段手动埋点能力：

- `AgentOpsClient`
- `trace()` 和 `span()` 上下文管理
- Trace 结束时批量上报一个 Run 和多个 Spans
- Span 自动记录开始、结束、耗时、状态和异常信息
- 上报失败默认不影响业务主流程
- 可配合仓库根目录的 `scripts/verify_sdk_ingest.py` 验证 SDK -> Ingestion -> Runs 查询链路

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

## 当前边界

- 当前 SDK 使用同步上报，适合开发、演示和轻量接入。
- `raise_report_errors=False` 为默认值，上报失败会记录到 `client.last_error`，但不会打断业务流程。
- LangGraph callback、环境变量初始化、批量缓冲、脱敏策略和载荷截断会在后续阶段补齐。

后续阶段会继续实现：

- LangGraph callback
- 脱敏与载荷截断
