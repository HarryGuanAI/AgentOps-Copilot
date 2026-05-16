def redact_payload(payload: dict, redact_keys: set[str] | None = None) -> dict:
    keys = redact_keys or {"password", "token", "api_key", "secret"}
    return {key: "***" if key.lower() in keys else value for key, value in payload.items()}

