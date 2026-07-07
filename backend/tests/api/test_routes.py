from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.application.agent_service import AgentResult
from app.container import build_container
from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.settings import Settings


def _settings(tmp_path) -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="k", llm_model="m", db_path=str(tmp_path / "test.db"),
    )


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def test_post_agent_invokes_agent_service(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    sample_task = Task(
        id="ISSUE_1", title="Implement OTA rollback",
        status=TaskStatus.BACKLOG, project="ota", priority=Priority.HIGH,
        estimate_hours=8.0, created_at=_now(), updated_at=_now(),
    )
    container.agent_service = MagicMock()
    container.agent_service.run_agent.return_value = AgentResult(
        task=sample_task, estimate_reasoning="Similar OTA tasks took ~8h.", risk_flags=[],
    )
    app = create_app(container)
    client = TestClient(app)

    response = client.post("/api/agent", json={"prompt": "Implement OTA rollback, high priority"})

    assert response.status_code == 200
    body = response.json()
    assert body["task"]["id"] == "ISSUE_1"
    assert body["estimate_reasoning"] == "Similar OTA tasks took ~8h."


def test_get_tasks_returns_repository_list(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    container.repository.list_all = MagicMock(return_value=[
        Task(id="t1", title="x", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
    ])
    app = create_app(container)
    client = TestClient(app)

    response = client.get("/api/tasks")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_patch_task_status_updates_via_service(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    container.task_service = MagicMock()
    app = create_app(container)
    client = TestClient(app)

    response = client.patch("/api/tasks/t1/status", json={"status": "done"})

    assert response.status_code == 200
    container.task_service.update_status.assert_called_once()


def test_dashboard_status_breakdown_aggregates(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    container.repository.list_all = MagicMock(return_value=[
        Task(id="t1", title="x", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
        Task(id="t2", title="y", status=TaskStatus.DONE, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
    ])
    app = create_app(container)
    client = TestClient(app)

    response = client.get("/api/dashboard/status-breakdown")

    assert response.status_code == 200
    body = response.json()
    assert body["ota"]["in_progress"] == 1
    assert body["ota"]["done"] == 1