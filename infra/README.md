# 基础设施配置

本目录存放 AgentOps Copilot 的部署相关配置。

- `nginx/nginx.conf`：本地与演示环境的统一入口，负责转发前端页面、后端 API 和 Copilot SSE 流。

MVP 使用根目录 `docker-compose.yml` 启动 `frontend`、`backend`、`worker`、`postgres`、`redis` 和 `nginx`。

## 当前维护备注（2026-05-17）

- 本地统一入口为 `http://localhost`，Nginx 将 `/api/` 转发到 FastAPI 后端，将其他页面请求转发到 Next.js 前端。
- Copilot SSE 流式接口需要关闭代理缓冲，并保留较长读取超时。
- 重建 `backend` 或 `frontend` 后，如果 Nginx 仍连接旧容器导致 502，可执行 `docker compose restart nginx`。
- 外部 Agent 在 Docker 容器内接入本机 AgentOps Copilot 时，应使用 `http://host.docker.internal/api/v1/ingest/traces` 作为上报地址。
