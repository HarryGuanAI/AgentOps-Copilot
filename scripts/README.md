# 脚本目录

本目录用于保存初始化、Demo 数据和开发辅助脚本。

- `seed_demo_data.py`：幂等写入 RAG / Workflow Demo 数据，支持 `--reset-demo` 重建演示数据。
- `verify_copilot_model_real.py`：手动验证 `diagnoser=model_real` 真实模型诊断路径，输出诊断结论、证据引用数量和建议动作状态；缺少 `MODEL_API_KEY` 时会给出明确提示并退出。
- `verify_deepseek_evaluator.py`：手动验证真实 DeepSeek 评测模型路径，直接调用 OpenAI-compatible Chat Completions JSON Output，并校验 Evaluation 输出结构；缺少 `MODEL_API_KEY` 时不会发起 API 请求。
- `verify_sdk_ingest.py`：使用本仓库 Python SDK 上报一条测试 Trace，再通过 Runs API 查询 Run 和 Spans，验证 SDK -> Ingestion -> Runs 查询链路；设置 `AGENTOPS_VERIFY_USE_FROM_ENV=true` 时会使用 `AgentOpsClient.from_env()`，并可通过 `AGENTOPS_REDACT_KEYS` 和 `AGENTOPS_MAX_STRING_LENGTH` 验证 SDK 脱敏与截断配置。

前端 `frontend/scripts/` 下还提供页面级演示验证脚本，可通过 `npm run verify:runs`、`verify:evaluations`、`verify:alerts`、`verify:overview`、`verify:agents`、`verify:reports` 和 `verify:copilot` 验证核心 Demo 链路。

## 当前维护备注（2026-05-17）

- 页面验证脚本还应覆盖真实接入模式和演示模式切换，重点关注 `/overview`、`/agents`、`/runs`、`/evaluations`、`/alerts` 和 `/copilot`。
- `verify_sdk_ingest.py` 用于验证 SDK 到 Trace Ingestion API 的写入链路。
- 历史真实 Run 如果缺少 Evaluation，需要通过 Worker 评测流水线或维护脚本补评后，平均分、风险等级和运行诊断报告才会完整。
- 所有脚本输出应避免打印真实密钥、Authorization、Cookie 或完整敏感文档内容。
