# 基础设施配置

本目录存放 AgentOps Copilot 的部署相关配置。

- `nginx/nginx.conf`：本地与演示环境的统一入口，负责转发前端页面、后端 API 和 Copilot SSE 流。

MVP 使用根目录 `docker-compose.yml` 启动 `frontend`、`backend`、`worker`、`postgres`、`redis` 和 `nginx`。

