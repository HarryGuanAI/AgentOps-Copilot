# AgentOps Copilot

AgentOps Copilot 是一个面向企业 AI Agent 的可观测、自动评测与智能诊断平台。它可以采集 RAG 助手和业务流程 Agent 的运行轨迹，评估每次运行质量，发现异常行为，并通过对话式 Copilot 给出诊断结论、证据说明和优化建议。

## 核心能力

- **Trace 采集**：记录 LLM 调用、检索步骤、工具调用、LangGraph 节点、错误、延迟和成本。
- **自动评测**：评估 RAG 回答质量、流程执行正确性、工具调用合理性、风险合规性和任务完成度。
- **智能诊断**：通过 Copilot 分析异常运行、总结评测结果、生成优化建议和 Markdown 报告。
- **运维看板**：展示运行历史、成功率、失败分类、模型成本、响应延迟、风险事件和 Agent 版本对比。

## 目标接入项目

- **企业知识库 RAG 助手**：Next.js、FastAPI、PostgreSQL、pgvector、DashScope Embedding、DeepSeek Chat。
- **企业业务流程 Agent**：Next.js、FastAPI、PostgreSQL、LangGraph、OpenAI-compatible Chat Completions、JSON mode。

## 项目状态

当前项目已完成 Phase 0 和 Phase 1 的基础能力：工程骨架、Docker Compose 基础设施、核心数据模型、初始迁移和 Demo 数据初始化。

已完成的设计文档：

- [产品需求文档](docs/prd.md)
- [产品说明](docs/product-brief.md)
- [技术架构](docs/architecture.md)
- [数据模型](docs/data-model.md)
- [开发里程碑](docs/roadmap.md)

已创建的工程骨架：

- `frontend/`：Next.js 14、React、TypeScript、Tailwind CSS 控制台骨架。
- `backend/`：FastAPI、Alembic、Celery Worker 后端骨架。
- `sdk/`：Python SDK 包结构。
- `infra/`：Nginx 反向代理配置。
- `scripts/`：Demo 数据初始化脚本入口。
- `docker-compose.yml`：本地与演示环境一键启动编排。

已创建的核心数据能力：

- SQLAlchemy 核心模型。
- Alembic 初始迁移。
- 幂等 Demo seed 脚本。
- 第一条 RAG 幻觉风险核心案例。

## 本地启动

复制环境变量模板：

```bash
cp .env.example .env
```

启动基础服务：

```bash
docker compose up -d
```

健康检查：

```bash
curl http://localhost/health
curl http://localhost/api/v1/health
```

默认 Compose 只暴露 Nginx 的 `80` 端口。PostgreSQL 和 Redis 仅在内部网络中访问。

部署或演示前请修改 `.env` 中的 `AGENTOPS_API_KEY`、`ADMIN_PASSWORD` 和数据库密码。

## 初始化 Demo 数据

执行初始迁移和服务启动后，可以写入 Demo 数据：

```bash
docker compose exec backend python scripts/seed_demo_data.py --reset-demo
```

脚本会创建 RAG 助手、业务流程 Agent、版本、Runs、Trace Spans、Evidence、Evaluation、Alerts、Datasets、Evaluation Jobs 和 Reports。

核心 Demo 案例是“上海差旅住宿报销金额幻觉”：回答编造“650 元/天”，但检索证据没有支持该金额。
