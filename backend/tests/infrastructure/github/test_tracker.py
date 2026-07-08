from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

import httpx
import pytest

from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.infrastructure.github.tracker import GitHubTaskTracker
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        gh_token="ghp_test",
        gh_repo_owner="pmt563",
        gh_repo_name="task-board",
        zalo_bot_token="zalo_test",
        llm_base_url="https://api.openai.com/v1",
        llm_api_key="sk-test",
        llm_model="gpt-4o-mini",
    )


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def _sample_task() -> Task:
    return Task(
        id="temp",
        title="Fix rollback",
        status=TaskStatus.BACKLOG,
        project="ota",
        priority=Priority.HIGH,
        created_at=_now(),
        updated_at=_now(),
    )


@pytest.fixture
def mock_graphql_transport():
    responses = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        body = request.read().decode("utf-8", errors="ignore")
        responses.append((url, body))
        if "GetRepoId" in body or "repository(owner" in body:
            return httpx.Response(200, json={"data": {"repository": {"id": "REPO_NODE_ID"}}})
        if "createIssue" in body:
            data = {
                "data": {
                    "createIssue": {
                        "issue": {"id": "ISSUE_NODE_ID", "number": 42}
                    }
                }
            }
            return httpx.Response(200, json=data)
        if "updateProjectV2ItemFieldValue" in body:
            return httpx.Response(200, json={"data": {"update": {"projectItem": {"id": "PI"}}}})
        return httpx.Response(200, json={"data": {}})

    return handler, responses


def test_create_returns_task_with_github_node_id(mock_graphql_transport) -> None:
    handler, _ = mock_graphql_transport
    transport = httpx.MockTransport(handler)
    settings = _settings()

    with patch("httpx.Client", return_value=httpx.Client(transport=transport, base_url="https://api.github.com/graphql")):
        tracker = GitHubTaskTracker(settings)
        result = tracker.create(_sample_task())

    assert result.id == "ISSUE_NODE_ID"


def test_update_status_calls_graphql(mock_graphql_transport) -> None:
    handler, calls = mock_graphql_transport
    transport = httpx.MockTransport(handler)
    settings = _settings()

    with patch("httpx.Client", return_value=httpx.Client(transport=transport, base_url="https://api.github.com/graphql")):
        tracker = GitHubTaskTracker(settings)
        tracker.update_status("ISSUE_NODE_ID", "done")

    assert any("updateProjectV2ItemFieldValue" in b for _, b in calls)
