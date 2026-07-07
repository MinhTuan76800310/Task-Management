from __future__ import annotations

from fastapi.testclient import TestClient

from app.container import Container, build_container
from app.api.main import create_app
from app.settings import Settings


def _settings(tmp_path) -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="k", llm_model="m", db_path=str(tmp_path / "test.db"),
    )


def test_health_endpoint_returns_ok(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    app = create_app(container)
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_build_container_wires_all_services(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)

    assert container.agent_service is not None
    assert container.task_service is not None
    assert container.monitor_service is not None
    assert container.digest_service is not None
    assert container.notification_service is not None
