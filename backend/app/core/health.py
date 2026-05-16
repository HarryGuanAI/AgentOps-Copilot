from redis import Redis
from sqlalchemy import create_engine, text

from app.core.config import settings


def check_database() -> str:
    try:
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        with engine.connect() as connection:
            connection.execute(text("select 1"))
        engine.dispose()
    except Exception:
        return "error"
    return "ok"


def check_redis() -> str:
    try:
        client = Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        return "ok" if client.ping() else "error"
    except Exception:
        return "error"

