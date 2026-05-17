# 部署指南

本文档说明如何在本地或演示环境部署 AgentOps Copilot 第一版 MVP。当前部署方式基于 Docker Compose，适合产品演示、开源体验和小规模验证环境。

## 环境要求

- Docker Desktop 或 Docker Engine。
- Docker Compose v2。
- 可访问 Docker Hub，用于拉取基础镜像。
- 至少 4GB 可用内存。

## 启动步骤

复制环境变量模板：

```bash
cp .env.example .env
```

启动服务：

```bash
docker compose up -d
```

执行数据库迁移：

```bash
docker compose exec backend alembic upgrade head
```

写入 Demo 数据：

```bash
docker compose exec backend python scripts/seed_demo_data.py --reset-demo
```

访问控制台：

```text
http://localhost
```

## 健康检查

```bash
curl http://localhost/health
curl http://localhost/api/v1/health
curl http://localhost/api/v1/dashboard/overview
```

也可以查看服务状态：

```bash
docker compose ps
```

期望 PostgreSQL、Redis、Backend、Frontend 和 Nginx 为 healthy，Worker 为 running。

## 关键环境变量

```text
AGENTOPS_API_KEY=change-me
ADMIN_USERNAME=admin
ADMIN_PASSWORD=change-me
DATABASE_URL=postgresql+psycopg://agentops:agentops_password@postgres:5432/agentops
REDIS_URL=redis://redis:6379/0
MODEL_API_BASE=https://api.deepseek.com
MODEL_API_KEY=
EVALUATOR_MODE=rule
EVALUATOR_MODEL=deepseek-v4-flash
COPILOT_MODEL=deepseek-v4-flash
NEXT_PUBLIC_API_BASE=/api
INTERNAL_API_BASE=http://backend:8000/api
```

部署或公开演示前，请修改 `AGENTOPS_API_KEY`、`ADMIN_PASSWORD`、数据库密码和其他敏感配置。`.env` 不应提交到 Git。默认 `EVALUATOR_MODE=rule` 不调用外部模型；如需启用真实 DeepSeek Run 级评测，可设置 `EVALUATOR_MODE=model_real` 并配置 `MODEL_API_KEY`。

## 网络边界

默认 Compose 只暴露 Nginx 的 `80` 端口。PostgreSQL、Redis、Backend、Worker 和 Frontend 均位于内部网络，外部请求通过 Nginx 进入。

路由规则：

```text
/          -> frontend:3000
/api/      -> backend:8000/api/
/health    -> Nginx 健康检查
```

Copilot SSE 路径由 Nginx 关闭代理缓冲，以保证流式事件能正常返回。

## 验证命令

后端：

```bash
docker compose exec backend pytest
docker compose exec backend ruff check app tests
```

SDK：

```bash
cd sdk/python
python -m pytest
```

前端：

```bash
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

页面级演示验证：

```bash
npm --prefix frontend run verify:runs
npm --prefix frontend run verify:evaluations
npm --prefix frontend run verify:alerts
npm --prefix frontend run verify:overview
npm --prefix frontend run verify:agents
npm --prefix frontend run verify:reports
npm --prefix frontend run verify:copilot
```

## 数据重置

只重置 Demo 数据：

```bash
docker compose exec backend python scripts/seed_demo_data.py --reset-demo
```

该脚本只清理并重建 Demo 数据，不会主动清空后续通过 SDK 上报的真实数据。

## 生产化边界

当前 Compose 部署面向 MVP 演示和开源体验。生产环境建议补充 HTTPS、独立密钥管理、日志采集、备份策略、访问控制、监控告警和数据库高可用。

## 真实接入运维备注（2026-05-17）

- 真实 Agent 写入 Trace 后，需要 `worker` 正常运行才能生成 Evidence、Evaluation、风险等级和告警。
- 如果重建 `backend` 或 `frontend` 后浏览器访问 `http://localhost` 出现 502，可执行 `docker compose restart nginx` 让 Nginx 重新连接最新容器。
- 外部业务服务运行在 Docker 容器内时，`AGENTOPS_ENDPOINT` 应使用 `http://host.docker.internal/api/v1/ingest/traces`，避免容器内 `localhost` 指向自身。
- 生产环境应把 token、成本、模型名和版本信息作为可审计字段上报，但不能上报真实密钥、Authorization、Cookie 或完整敏感文档。
