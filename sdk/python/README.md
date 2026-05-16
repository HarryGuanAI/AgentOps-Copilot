# AgentOps Copilot Python SDK

Python SDK 用于把 RAG 助手和业务流程 Agent 的运行 Trace 上报到 AgentOps Copilot。

Phase 0 仅提供包结构；后续阶段会实现：

- `AgentOpsClient`
- `trace()` 和 `span()` 上下文管理
- LangGraph callback
- 失败不影响业务主流程的批量上报
- 脱敏与载荷截断

