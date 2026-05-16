from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.modules.alerts.models import Alert, AlertRule


CORE_ALERT_ID = "demo_alert_rag_amount_missing_citation"
CORE_REPORT_ID = "demo_report_shanghai_diagnosis"
CORE_RULE_ID = "demo_rule_hallucination_risk"


def test_alerts_api_lists_details_and_updates_status() -> None:
    _reset_core_alert()
    client = TestClient(app)

    list_response = client.get("/api/v1/alerts?status=open&page_size=10")
    assert list_response.status_code == 200
    alerts = list_response.json()
    assert alerts["total"] >= 1
    assert any(item["id"] == CORE_ALERT_ID for item in alerts["items"])
    core_alert = next(item for item in alerts["items"] if item["id"] == CORE_ALERT_ID)
    assert core_alert["agent"]["id"] == "demo_agent_enterprise_rag"
    assert core_alert["run"]["id"] == "demo_run_rag_shanghai_travel_hallucination"
    assert core_alert["rule"]["id"] == "demo_rule_hallucination_risk"

    detail_response = client.get(f"/api/v1/alerts/{CORE_ALERT_ID}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["title"] == "金额类回答缺少引用"
    assert detail["evidence"]["run_id"] == "demo_run_rag_shanghai_travel_hallucination"
    assert "加入回归测试集" in detail["suggested_actions"]
    assert detail["acknowledged_at"] is None
    assert detail["resolved_at"] is None

    acknowledged_response = client.patch(f"/api/v1/alerts/{CORE_ALERT_ID}", json={"status": "acknowledged"})
    assert acknowledged_response.status_code == 200
    acknowledged = acknowledged_response.json()
    assert acknowledged["status"] == "acknowledged"
    assert acknowledged["acknowledged_at"] is not None
    assert acknowledged["resolved_at"] is None

    resolved_response = client.patch(f"/api/v1/alerts/{CORE_ALERT_ID}", json={"status": "resolved"})
    assert resolved_response.status_code == 200
    resolved = resolved_response.json()
    assert resolved["status"] == "resolved"
    assert resolved["acknowledged_at"] is not None
    assert resolved["resolved_at"] is not None
    _reset_core_alert()


def test_alert_rules_api_lists_and_updates_thresholds() -> None:
    _reset_core_rule()
    client = TestClient(app)

    list_response = client.get("/api/v1/alert-rules?page_size=10")
    assert list_response.status_code == 200
    rules = list_response.json()
    assert rules["total"] >= 1
    assert any(item["id"] == CORE_RULE_ID for item in rules["items"])

    update_response = client.patch(
        f"/api/v1/alert-rules/{CORE_RULE_ID}",
        json={
            "enabled": False,
            "thresholds": {"hallucination_risk": 85},
            "window_minutes": 120,
            "severity": "warning",
        },
    )
    assert update_response.status_code == 200
    rule = update_response.json()
    assert rule["enabled"] is False
    assert rule["thresholds"]["hallucination_risk"] == 85
    assert rule["window_minutes"] == 120
    assert rule["severity"] == "warning"
    _reset_core_rule()


def test_reports_api_lists_and_returns_markdown_detail() -> None:
    client = TestClient(app)

    list_response = client.get("/api/v1/reports?page_size=10")
    assert list_response.status_code == 200
    reports = list_response.json()
    assert reports["total"] >= 1
    assert any(item["id"] == CORE_REPORT_ID for item in reports["items"])
    core_report = next(item for item in reports["items"] if item["id"] == CORE_REPORT_ID)
    assert core_report["report_type"] == "diagnosis"
    assert core_report["agent"]["id"] == "demo_agent_enterprise_rag"
    assert core_report["run"]["id"] == "demo_run_rag_shanghai_travel_hallucination"

    detail_response = client.get(f"/api/v1/reports/{CORE_REPORT_ID}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["title"] == "上海差旅住宿报销异常诊断报告"
    assert detail["content_markdown"].startswith("# 上海差旅住宿报销异常诊断报告")
    assert detail["scope"]["source"] == "demo"


def test_reports_api_saves_markdown_report() -> None:
    client = TestClient(app)

    create_response = client.post(
        "/api/v1/reports",
        json={
            "report_type": "diagnosis",
            "title": "Phase 6 API 保存报告",
            "scope": {"source": "test", "run_id": "demo_run_rag_shanghai_travel_hallucination"},
            "content_markdown": "# Phase 6 API 保存报告\n\n该报告用于验证 Markdown 报告保存接口。",
            "agent_id": "demo_agent_enterprise_rag",
            "run_id": "demo_run_rag_shanghai_travel_hallucination",
            "created_by": "api",
        },
    )
    assert create_response.status_code == 201
    report = create_response.json()
    assert report["id"].startswith("report_")
    assert report["title"] == "Phase 6 API 保存报告"
    assert report["agent"]["id"] == "demo_agent_enterprise_rag"
    assert report["run"]["id"] == "demo_run_rag_shanghai_travel_hallucination"

    detail_response = client.get(f"/api/v1/reports/{report['id']}")
    assert detail_response.status_code == 200
    assert detail_response.json()["content_markdown"].startswith("# Phase 6 API 保存报告")


def _reset_core_alert() -> None:
    with SessionLocal() as session:
        alert = session.get(Alert, CORE_ALERT_ID)
        if alert is not None:
            alert.status = "open"
            alert.acknowledged_at = None
            alert.resolved_at = None
            session.commit()


def _reset_core_rule() -> None:
    with SessionLocal() as session:
        rule = session.get(AlertRule, CORE_RULE_ID)
        if rule is not None:
            rule.enabled = True
            rule.thresholds = {"hallucination_risk": 80}
            rule.window_minutes = 60
            rule.severity = "critical"
            session.commit()
