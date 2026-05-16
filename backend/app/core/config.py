from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AgentOps Copilot API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "demo"
    DEMO_MODE: bool = True
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = "postgresql+psycopg://agentops:agentops_password@postgres:5432/agentops"
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"

    AGENTOPS_API_KEY: str = "change-me"
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "change-me"

    MODEL_API_BASE: str = "https://api.deepseek.com"
    MODEL_API_KEY: str = ""
    EVALUATOR_MODE: str = "rule"
    EVALUATOR_MODEL: str = "deepseek-v4-flash"
    COPILOT_MODEL: str = "deepseek-v4-flash"
    MODEL_TIMEOUT_SECONDS: int = 60
    MODEL_MAX_RETRIES: int = 2

    # Docker 健康检查开启真实依赖探测；本地单元测试默认不要求数据库和 Redis 存在。
    HEALTH_CHECK_DEPENDENCIES: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
