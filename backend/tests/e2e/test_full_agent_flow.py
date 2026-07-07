from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.application.agent_service import AgentResult
from app.container import build_container
from app.domain.entities import Task, RiskFlag
from app.domain.enums import Priority, TaskStatus
from app.settings import Settings


def _settings(tmp_path) -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="k", llm_model="m", db_path=str(tmp_path / "e2e.db"),
    )


def test_e2e_agent_flow(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    fake_task = Task(
        id="ISSUE_E2E", title="Implement OTA rollback",
        status=TaskStatus.BACKLOG, project="ota", priority=Priority.HIGH,
        description="Rollback module for OTA updates",
        estimate_hours=8.0, created_at=now, updated_at=now,
    )
    container.agent_service = MagicMock()
    container.agent_service.run_agent.return_value = AgentResult(
        task=fake_task,
        estimate_reasoning="similar OTA tasks took ~8h",
        risk_flags=[RiskFlag(kind="estimate_outlier", severity="high", task_id="ISSUE_E2E", message="30h vs 8h average")],
    )
    container.repository = MagicMock()
    container.repository.upsert = MagicMock()
    app = create_app(container)
    client = TestClient(app)

    response = client.post("/api/agent", json={"prompt": "Implement OTA rollback, high priority"})

    assert response.status_code == 200
    body = response.json()
    assert body["task"]["id"] == "ISSUE_E2E"
    assert body["risk_flags"][0]["kind"] == "estimate_outlier"