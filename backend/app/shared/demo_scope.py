from __future__ import annotations

from sqlalchemy.sql.elements import ColumnElement


def exclude_demo_records(model: type) -> ColumnElement[bool]:
    return ~model.id.like("demo_%")


def exclude_demo_agents(agent_model: type) -> ColumnElement[bool]:
    return exclude_demo_records(agent_model) & (agent_model.environment != "demo")
