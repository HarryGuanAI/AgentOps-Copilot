"""initial schema

Revision ID: 202605160001
Revises:
Create Date: 2026-05-16 02:05:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "202605160001"
down_revision = None
branch_labels = None
depends_on = None

json_object = sa.text("'{}'::jsonb")
json_array = sa.text("'[]'::jsonb")
now = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "agents",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("agent_type", sa.String(length=40), nullable=False),
        sa.Column("environment", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="active"),
        sa.Column("owner", sa.String(length=120)),
        sa.Column("integration_type", sa.String(length=80), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True)),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.UniqueConstraint("name", "agent_type", "environment", name="uq_agents_identity"),
    )
    op.create_index("ix_agents_agent_type", "agents", ["agent_type"])
    op.create_index("ix_agents_environment", "agents", ["environment"])
    op.create_index("ix_agents_status", "agents", ["status"])
    op.create_index("ix_agents_last_seen_at", "agents", ["last_seen_at"])

    op.create_table(
        "agent_versions",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("agent_id", sa.String(length=64), sa.ForeignKey("agents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.String(length=80), nullable=False),
        sa.Column("model_name", sa.String(length=120)),
        sa.Column("prompt_hash", sa.String(length=120)),
        sa.Column("config", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("release_notes", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.UniqueConstraint("agent_id", "version", "prompt_hash", name="uq_agent_versions_identity"),
    )
    op.create_index("ix_agent_versions_agent_id", "agent_versions", ["agent_id"])
    op.create_index("ix_agent_versions_version", "agent_versions", ["version"])
    op.create_index("ix_agent_versions_is_active", "agent_versions", ["is_active"])

    op.create_table(
        "runs",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("agent_id", sa.String(length=64), sa.ForeignKey("agents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("agent_version_id", sa.String(length=64), sa.ForeignKey("agent_versions.id", ondelete="SET NULL")),
        sa.Column("trace_id", sa.String(length=160), nullable=False, unique=True),
        sa.Column("source", sa.String(length=40), nullable=False),
        sa.Column("user_input", sa.Text, nullable=False),
        sa.Column("input_summary", sa.String(length=500)),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("failure_reason", sa.String(length=160)),
        sa.Column("risk_level", sa.String(length=40)),
        sa.Column("overall_score", sa.Integer),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("latency_ms", sa.Integer),
        sa.Column("total_tokens", sa.Integer),
        sa.Column("estimated_cost", sa.Numeric(12, 6)),
        sa.Column("alert_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_runs_agent_id", "runs", ["agent_id"])
    op.create_index("ix_runs_agent_version_id", "runs", ["agent_version_id"])
    op.create_index("ix_runs_trace_id", "runs", ["trace_id"])
    op.create_index("ix_runs_source", "runs", ["source"])
    op.create_index("ix_runs_status", "runs", ["status"])
    op.create_index("ix_runs_failure_reason", "runs", ["failure_reason"])
    op.create_index("ix_runs_risk_level", "runs", ["risk_level"])
    op.create_index("ix_runs_overall_score", "runs", ["overall_score"])
    op.create_index("ix_runs_started_at", "runs", ["started_at"])
    op.create_index("ix_runs_agent_started_at", "runs", ["agent_id", "started_at"])
    op.create_index("ix_runs_version_started_at", "runs", ["agent_version_id", "started_at"])
    op.create_index("ix_runs_status_started_at", "runs", ["status", "started_at"])
    op.create_index("ix_runs_risk_started_at", "runs", ["risk_level", "started_at"])

    op.create_table(
        "spans",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("run_id", sa.String(length=64), sa.ForeignKey("runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("span_id", sa.String(length=160), nullable=False),
        sa.Column("parent_span_id", sa.String(length=160)),
        sa.Column("span_type", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("latency_ms", sa.Integer),
        sa.Column("input_payload", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("output_payload", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("error_payload", postgresql.JSONB),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.UniqueConstraint("run_id", "span_id", name="uq_spans_run_span_id"),
    )
    op.create_index("ix_spans_run_id", "spans", ["run_id"])
    op.create_index("ix_spans_started_at", "spans", ["started_at"])
    op.create_index("ix_spans_run_started_at", "spans", ["run_id", "started_at"])
    op.create_index("ix_spans_span_type", "spans", ["span_type"])
    op.create_index("ix_spans_status", "spans", ["status"])

    op.create_table(
        "run_evidence",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("run_id", sa.String(length=64), sa.ForeignKey("runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("evidence_type", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("summary", sa.Text),
        sa.Column("payload", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_run_evidence_run_id", "run_evidence", ["run_id"])
    op.create_index("ix_run_evidence_evidence_type", "run_evidence", ["evidence_type"])

    op.create_table(
        "evaluations",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("run_id", sa.String(length=64), sa.ForeignKey("runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("evaluation_type", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("score", sa.Integer, nullable=False),
        sa.Column("risk_level", sa.String(length=40), nullable=False),
        sa.Column("metrics", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("judge_output", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("suggestions", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("model_name", sa.String(length=120)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_evaluations_run_id", "evaluations", ["run_id"])
    op.create_index("ix_evaluations_evaluation_type", "evaluations", ["evaluation_type"])
    op.create_index("ix_evaluations_score", "evaluations", ["score"])
    op.create_index("ix_evaluations_risk_level", "evaluations", ["risk_level"])
    op.create_index("ix_evaluations_created_at", "evaluations", ["created_at"])

    op.create_table(
        "datasets",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("agent_type", sa.String(length=40), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("case_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_datasets_agent_type", "datasets", ["agent_type"])
    op.create_index("ix_datasets_created_at", "datasets", ["created_at"])

    op.create_table(
        "dataset_cases",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("dataset_id", sa.String(length=64), sa.ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("agent_type", sa.String(length=40), nullable=False),
        sa.Column("input_payload", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("expected_behavior", sa.Text, nullable=False),
        sa.Column("evaluation_criteria", postgresql.JSONB, nullable=False, server_default=json_array),
        sa.Column("source_run_id", sa.String(length=64), sa.ForeignKey("runs.id", ondelete="SET NULL")),
        sa.Column("tags", postgresql.JSONB, nullable=False, server_default=json_array),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_dataset_cases_dataset_id", "dataset_cases", ["dataset_id"])
    op.create_index("ix_dataset_cases_agent_type", "dataset_cases", ["agent_type"])
    op.create_index("ix_dataset_cases_source_run_id", "dataset_cases", ["source_run_id"])

    op.create_table(
        "evaluation_jobs",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=240), nullable=False),
        sa.Column("dataset_id", sa.String(length=64), sa.ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("agent_id", sa.String(length=64), sa.ForeignKey("agents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("agent_version_id", sa.String(length=64), sa.ForeignKey("agent_versions.id", ondelete="SET NULL")),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("trigger_type", sa.String(length=80), nullable=False),
        sa.Column("pass_rate", sa.Numeric(6, 2)),
        sa.Column("average_score", sa.Numeric(6, 2)),
        sa.Column("failed_case_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("risk_summary", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("summary", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("error_message", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_evaluation_jobs_dataset_id", "evaluation_jobs", ["dataset_id"])
    op.create_index("ix_evaluation_jobs_agent_id", "evaluation_jobs", ["agent_id"])
    op.create_index("ix_evaluation_jobs_agent_version_id", "evaluation_jobs", ["agent_version_id"])
    op.create_index("ix_evaluation_jobs_status", "evaluation_jobs", ["status"])
    op.create_index("ix_evaluation_jobs_created_at", "evaluation_jobs", ["created_at"])
    op.create_index("ix_evaluation_jobs_agent_created_at", "evaluation_jobs", ["agent_id", "created_at"])

    op.create_table(
        "evaluation_case_results",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("job_id", sa.String(length=64), sa.ForeignKey("evaluation_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dataset_case_id", sa.String(length=64), sa.ForeignKey("dataset_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("score", sa.Integer, nullable=False),
        sa.Column("risk_level", sa.String(length=40), nullable=False),
        sa.Column("metrics", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("actual_output", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("judge_output", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("suggestions", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_evaluation_case_results_job_id", "evaluation_case_results", ["job_id"])
    op.create_index("ix_evaluation_case_results_dataset_case_id", "evaluation_case_results", ["dataset_case_id"])
    op.create_index("ix_evaluation_case_results_status", "evaluation_case_results", ["status"])
    op.create_index("ix_evaluation_case_results_risk_level", "evaluation_case_results", ["risk_level"])
    op.create_index("ix_evaluation_case_results_score", "evaluation_case_results", ["score"])

    op.create_table(
        "alert_rules",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("rule_type", sa.String(length=80), nullable=False),
        sa.Column("agent_id", sa.String(length=64), sa.ForeignKey("agents.id", ondelete="CASCADE")),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("thresholds", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("window_minutes", sa.Integer, nullable=False, server_default="60"),
        sa.Column("severity", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_alert_rules_rule_type", "alert_rules", ["rule_type"])
    op.create_index("ix_alert_rules_agent_id", "alert_rules", ["agent_id"])
    op.create_index("ix_alert_rules_enabled", "alert_rules", ["enabled"])

    op.create_table(
        "alerts",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("agent_id", sa.String(length=64), sa.ForeignKey("agents.id", ondelete="CASCADE")),
        sa.Column("run_id", sa.String(length=64), sa.ForeignKey("runs.id", ondelete="CASCADE")),
        sa.Column("rule_id", sa.String(length=64), sa.ForeignKey("alert_rules.id", ondelete="SET NULL")),
        sa.Column("alert_type", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("evidence", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("suggested_actions", postgresql.JSONB, nullable=False, server_default=json_array),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True)),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_alerts_agent_id", "alerts", ["agent_id"])
    op.create_index("ix_alerts_agent_created_at", "alerts", ["agent_id", "created_at"])
    op.create_index("ix_alerts_run_id", "alerts", ["run_id"])
    op.create_index("ix_alerts_rule_id", "alerts", ["rule_id"])
    op.create_index("ix_alerts_status", "alerts", ["status"])
    op.create_index("ix_alerts_severity", "alerts", ["severity"])
    op.create_index("ix_alerts_alert_type", "alerts", ["alert_type"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])

    op.create_table(
        "copilot_sessions",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("scope", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_copilot_sessions_created_at", "copilot_sessions", ["created_at"])
    op.create_index("ix_copilot_sessions_updated_at", "copilot_sessions", ["updated_at"])

    op.create_table(
        "copilot_messages",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(length=40), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("scope", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("evidence_refs", postgresql.JSONB, nullable=False, server_default=json_array),
        sa.Column("action_refs", postgresql.JSONB, nullable=False, server_default=json_array),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_copilot_messages_session_id", "copilot_messages", ["session_id"])
    op.create_index("ix_copilot_messages_session_created_at", "copilot_messages", ["session_id", "created_at"])
    op.create_index("ix_copilot_messages_role", "copilot_messages", ["role"])
    op.create_index("ix_copilot_messages_created_at", "copilot_messages", ["created_at"])

    op.create_table(
        "copilot_actions",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message_id", sa.String(length=64), sa.ForeignKey("copilot_messages.id", ondelete="SET NULL")),
        sa.Column("action_type", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("payload", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("result_payload", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("confirmed_at", sa.DateTime(timezone=True)),
        sa.Column("executed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_copilot_actions_session_id", "copilot_actions", ["session_id"])
    op.create_index("ix_copilot_actions_status", "copilot_actions", ["status"])
    op.create_index("ix_copilot_actions_action_type", "copilot_actions", ["action_type"])
    op.create_index("ix_copilot_actions_created_at", "copilot_actions", ["created_at"])

    op.create_table(
        "reports",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("report_type", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("scope", postgresql.JSONB, nullable=False, server_default=json_object),
        sa.Column("content_markdown", sa.Text, nullable=False),
        sa.Column("agent_id", sa.String(length=64), sa.ForeignKey("agents.id", ondelete="SET NULL")),
        sa.Column("run_id", sa.String(length=64), sa.ForeignKey("runs.id", ondelete="SET NULL")),
        sa.Column("evaluation_job_id", sa.String(length=64), sa.ForeignKey("evaluation_jobs.id", ondelete="SET NULL")),
        sa.Column("created_by", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_index("ix_reports_report_type", "reports", ["report_type"])
    op.create_index("ix_reports_agent_id", "reports", ["agent_id"])
    op.create_index("ix_reports_run_id", "reports", ["run_id"])
    op.create_index("ix_reports_evaluation_job_id", "reports", ["evaluation_job_id"])
    op.create_index("ix_reports_created_at", "reports", ["created_at"])


def downgrade() -> None:
    for table_name in [
        "reports",
        "copilot_actions",
        "copilot_messages",
        "copilot_sessions",
        "alerts",
        "alert_rules",
        "evaluation_case_results",
        "evaluation_jobs",
        "dataset_cases",
        "datasets",
        "evaluations",
        "run_evidence",
        "spans",
        "runs",
        "agent_versions",
        "agents",
    ]:
        op.drop_table(table_name)
