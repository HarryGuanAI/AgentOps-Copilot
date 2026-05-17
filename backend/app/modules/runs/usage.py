from __future__ import annotations

from decimal import Decimal
import json
import math
from typing import Any

from app.modules.runs.models import Run, Span

ESTIMATED_COST_PER_TOKEN = Decimal("0.000002")
TOKEN_CHARS = 4
TOKEN_KEYS = {"total_tokens", "prompt_tokens", "completion_tokens", "input_tokens", "output_tokens"}
COST_KEYS = {"estimated_cost", "cost", "total_cost"}


def usage_tokens_for_run(run: Run) -> int:
    if run.total_tokens is not None:
        return run.total_tokens

    explicit_tokens = _tokens_from_payload(run.metadata_)
    for span in run.spans:
        explicit_tokens += _tokens_from_span(span)
    if explicit_tokens > 0:
        return explicit_tokens

    text = _usage_text(run)
    if not text:
        return 0
    return max(1, math.ceil(len(text) / TOKEN_CHARS))


def usage_cost_for_run(run: Run) -> Decimal:
    if run.estimated_cost is not None:
        return Decimal(run.estimated_cost)

    explicit_cost = _cost_from_payload(run.metadata_)
    for span in run.spans:
        explicit_cost += _cost_from_payload(span.metadata_)
        explicit_cost += _cost_from_payload(span.output_payload)
    if explicit_cost > 0:
        return explicit_cost

    return Decimal(usage_tokens_for_run(run)) * ESTIMATED_COST_PER_TOKEN


def _tokens_from_span(span: Span) -> int:
    return (
        _tokens_from_payload(span.metadata_)
        + _tokens_from_payload(span.input_payload)
        + _tokens_from_payload(span.output_payload)
        + _tokens_from_payload(span.error_payload)
    )


def _tokens_from_payload(payload: Any) -> int:
    if isinstance(payload, dict):
        total_tokens = _int_value(payload.get("total_tokens"))
        if total_tokens is not None:
            return total_tokens

        direct_tokens = sum(_int_value(payload.get(key)) or 0 for key in TOKEN_KEYS if key != "total_tokens")
        nested_tokens = sum(
            _tokens_from_payload(value)
            for key, value in payload.items()
            if key not in TOKEN_KEYS and key not in COST_KEYS
        )
        return direct_tokens + nested_tokens

    if isinstance(payload, list):
        return sum(_tokens_from_payload(item) for item in payload)

    return 0


def _cost_from_payload(payload: Any) -> Decimal:
    if isinstance(payload, dict):
        direct_cost = sum((_decimal_value(payload.get(key)) or Decimal("0")) for key in COST_KEYS)
        nested_cost = sum(
            _cost_from_payload(value)
            for key, value in payload.items()
            if key not in TOKEN_KEYS and key not in COST_KEYS
        )
        return direct_cost + nested_cost

    if isinstance(payload, list):
        return sum((_cost_from_payload(item) for item in payload), Decimal("0"))

    return Decimal("0")


def _usage_text(run: Run) -> str:
    parts: list[Any] = [run.user_input, run.input_summary, run.metadata_]
    for span in run.spans:
        parts.extend([span.input_payload, span.output_payload, span.error_payload, span.metadata_])
    return json.dumps(parts, ensure_ascii=False, default=str)


def _int_value(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _decimal_value(value: Any) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return Decimal(str(value))
    except Exception:
        return None
