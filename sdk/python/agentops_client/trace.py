from contextlib import contextmanager
from collections.abc import Iterator


@contextmanager
def trace() -> Iterator[None]:
    """Trace 上下文管理器占位，Phase 3 会实现批量采集和上报。"""
    yield


@contextmanager
def span() -> Iterator[None]:
    """Span 上下文管理器占位，Phase 3 会实现耗时、异常和载荷记录。"""
    yield

