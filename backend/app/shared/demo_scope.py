from __future__ import annotations

from sqlalchemy.sql.elements import ColumnElement

HIDDEN_AGENT_ENVIRONMENTS = ("demo", "test", "sdk_verify")
HIDDEN_RUN_SOURCES = ("demo", "test")


def exclude_demo_records(model: type) -> ColumnElement[bool]:
    return ~model.id.like("demo_%")


def exclude_demo_agents(agent_model: type) -> ColumnElement[bool]:
    return exclude_demo_records(agent_model) & agent_model.environment.notin_(HIDDEN_AGENT_ENVIRONMENTS)


def exclude_demo_runs(run_model: type, agent_model: type) -> ColumnElement[bool]:
    return (
        exclude_demo_records(run_model)
        & run_model.source.notin_(HIDDEN_RUN_SOURCES)
        & ~run_model.trace_id.like("trace_probe_%")
        & exclude_demo_agents(agent_model)
    )
