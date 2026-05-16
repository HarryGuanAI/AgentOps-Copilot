from app.modules.evaluations.model_evaluator import (
    ModelEvaluationError,
    OpenAICompatibleEvaluationModelClient,
    parse_model_evaluation_result,
)


def test_openai_compatible_evaluation_client_posts_deepseek_chat_completion_and_parses_json() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: int):
        recorded_request["url"] = url
        recorded_request["headers"] = headers
        recorded_request["json"] = json
        recorded_request["timeout"] = timeout
        return {
            "status_code": 200,
            "body": {
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"evaluation_type":"rag_run","status":"warning","score":71,'
                                '"risk_level":"medium",'
                                '"metrics":{"groundedness":66,"citation_coverage":70,"hallucination_risk":61},'
                                '"judge_output":{"summary":"Evidence is incomplete."},'
                                '"suggestions":{"retrieval":"Add policy-specific retrieval."}}'
                            )
                        }
                    }
                ]
            },
        }

    client = OpenAICompatibleEvaluationModelClient(
        api_base="https://api.deepseek.com/",
        api_key="test-key",
        model="deepseek-v4-flash",
        timeout_seconds=20,
        max_retries=0,
        post=fake_post,
    )

    result = client.create_run_evaluation({"task": "run_evaluation", "run": {"run_id": "run_1"}})

    assert result["score"] == 71
    assert recorded_request["url"] == "https://api.deepseek.com/chat/completions"
    assert recorded_request["headers"]["Authorization"] == "Bearer test-key"
    assert recorded_request["json"]["model"] == "deepseek-v4-flash"
    assert recorded_request["json"]["response_format"] == {"type": "json_object"}
    assert "json" in recorded_request["json"]["messages"][0]["content"].lower()
    assert recorded_request["json"]["messages"][1]["role"] == "user"
    assert recorded_request["timeout"] == 20


def test_model_evaluation_result_validation_rejects_invalid_structure() -> None:
    try:
        parse_model_evaluation_result(
            {
                "evaluation_type": "rag_run",
                "status": "warning",
                "score": 101,
                "risk_level": "high",
                "metrics": {"hallucination_risk": 88},
                "judge_output": {"summary": "out of range"},
                "suggestions": {"retrieval": "fix"},
            },
            fallback_evaluation_type="rag_run",
        )
    except ModelEvaluationError as exc:
        assert "score" in str(exc)
    else:
        raise AssertionError("Invalid model evaluation output must be rejected.")
