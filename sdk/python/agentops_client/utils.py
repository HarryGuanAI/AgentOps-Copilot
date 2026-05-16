from __future__ import annotations

from typing import Any


DEFAULT_REDACT_KEYS = {"password", "token", "api_key", "secret", "authorization"}
DEFAULT_MAX_STRING_LENGTH = 8192
REDACTED_VALUE = "***"
TRUNCATED_SUFFIX = "...[truncated]"


def redact_payload(
    payload: Any,
    redact_keys: set[str] | None = None,
    max_string_length: int = DEFAULT_MAX_STRING_LENGTH,
) -> Any:
    keys = {key.lower() for key in (redact_keys or DEFAULT_REDACT_KEYS)}
    if isinstance(payload, dict):
        return {
            key: REDACTED_VALUE if str(key).lower() in keys else redact_payload(value, keys, max_string_length)
            for key, value in payload.items()
        }
    if isinstance(payload, list):
        return [redact_payload(item, keys, max_string_length) for item in payload]
    if isinstance(payload, str) and len(payload) > max_string_length:
        keep_length = max_string_length - len(TRUNCATED_SUFFIX)
        if keep_length <= 0:
            return TRUNCATED_SUFFIX[:max_string_length]
        return f"{payload[:keep_length]}{TRUNCATED_SUFFIX}"
    return payload
