from __future__ import annotations

from agentops_client import AgentOpsClient, AgentOpsLangGraphCallback


def test_langgraph_callback_records_workflow_node_tool_call_and_approval_spans() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_request["json"] = json
        return {"status_code": 202, "body": {"trace_id": json["run"]["trace_id"]}}

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="报价流程 Agent",
        agent_type="workflow",
        agent_version="v-callback",
        redact_keys={"secret", "authorization"},
        max_string_length=64,
        post=fake_post,
    )
    callback = AgentOpsLangGraphCallback(
        client=client,
        user_input="帮我给 A 客户生成 8 折报价并提交审批",
        trace_id="trace_langgraph_test",
        metadata={"workflow": "quote_approval"},
    )

    callback.start_run()
    callback.on_node_start(
        "parse_task",
        input_payload={"task": "create_quote", "secret": "node-secret"},
        metadata={"node_type": "planner"},
    )
    callback.on_node_end("parse_task", output_payload={"intent": "quote"})
    callback.on_tool_start(
        "create_quote",
        input_payload={"discount": 0.8, "headers": {"authorization": "Bearer token"}},
    )
    callback.on_tool_end("create_quote", output_payload={"quote_id": "quote-001", "raw": "A" * 100})
    callback.on_approval_start("discount_approval", input_payload={"threshold": 0.85})
    callback.on_approval_end("discount_approval", output_payload={"required": True})
    callback.end_run()

    payload = recorded_request["json"]
    assert payload["run"]["trace_id"] == "trace_langgraph_test"
    assert payload["run"]["integration_type"] == "langgraph_callback"
    assert payload["run"]["metadata"]["workflow"] == "quote_approval"
    assert [span["span_type"] for span in payload["spans"]] == [
        "workflow_node",
        "tool_call",
        "approval",
    ]
    assert payload["spans"][0]["name"] == "parse_task"
    assert payload["spans"][0]["input_payload"]["secret"] == "***"
    assert payload["spans"][0]["output_payload"] == {"intent": "quote"}
    assert payload["spans"][1]["name"] == "create_quote"
    assert payload["spans"][1]["input_payload"]["headers"]["authorization"] == "***"
    assert len(payload["spans"][1]["output_payload"]["raw"]) == 64
    assert payload["spans"][1]["output_payload"]["raw"].endswith("...[truncated]")
    assert payload["spans"][2]["name"] == "discount_approval"
    assert payload["spans"][2]["output_payload"] == {"required": True}


def test_langgraph_callback_marks_failed_tool_and_run_without_swallowing_exception() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_request["json"] = json
        return {"status_code": 202, "body": {}}

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="报价流程 Agent",
        agent_type="workflow",
        post=fake_post,
    )
    callback = AgentOpsLangGraphCallback(
        client=client,
        user_input="生成报价",
        trace_id="trace_langgraph_failed_tool",
    )
    error = RuntimeError("审批服务不可用")

    callback.start_run()
    callback.on_tool_start("submit_approval", input_payload={"quote_id": "quote-001"})
    returned_error = callback.on_tool_error("submit_approval", error)
    callback.end_run(error)

    payload = recorded_request["json"]
    assert returned_error is error
    assert payload["run"]["status"] == "failed"
    assert payload["run"]["failure_reason"] == "RuntimeError: 审批服务不可用"
    assert payload["spans"][0]["status"] == "failed"
    assert payload["spans"][0]["error_payload"] == {
        "type": "RuntimeError",
        "message": "审批服务不可用",
    }
