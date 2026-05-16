from __future__ import annotations

from typing import Any


DEFAULT_REDACT_KEYS = {"password", "token", "api_key", "secret", "authorization"}
REDACTED_VALUE = "***"


def redact_payload(payload: Any, redact_keys: set[str] | None = None) -> Any:
    keys = {key.lower() for key in (redact_keys or DEFAULT_REDACT_KEYS)}
    if isinstance(payload, dict):
        return {
            key: REDACTED_VALUE if str(key).lower() in keys else redact_payload(value, keys)
            for key, value in payload.items()
        }
    if isinstance(payload, list):
        return [redact_payload(item, keys) for item in payload]
    return payload
