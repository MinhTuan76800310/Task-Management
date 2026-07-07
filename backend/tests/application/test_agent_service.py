from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from app.application.agent_service import AgentResult, AgentService
from app.application.estimate_service import EstimateResult, EstimateService
from app.domain.entities import RiskFlag, Task
from app.domain.enums import Priority, TaskStatus


class FakeLLM:
    def __init__(self, plan: str, parse_calls: list[str] | None = None) -> None:
        self._plan = plan
        self._calls = parse_calls or []

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self._calls.append(user_prompt)
        return self._plan


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def fake_stack(tmp_path):
    llm = FakeLLM(
        plan=(
            "TITLE: Implement OTA rollback\n"
            "PROJECT: ota\n"
            "PRIORITY: high\n"
            "DESCRIPTION: Build rollback module for OTA updates"
        )
    )
    estimate_service = MagicMock(spec=EstimateService)
    estimate_service.estimate.return_value = EstimateResult(
        hours=8.0, confidence=0.7, reasoning="Similar OTA tasks took ~8h."
    )
    repo = MagicMock()
    repo.historical_avg_hours.return_value = 0.0
    tracker = MagicMock()
    tracker.create.return_value = Task(
        id="ISSUE_1",
        title="Implement OTA rollback",
        status=TaskStatus.BACKLOG,
        project="ota",
        priority=Priority.HIGH,
        description="Build rollback module for OTA updates",
        estimate_hours=8.0,
        created_at=_now(),
        updated_at=_now(),
    )
    notifier = MagicMock()
    return llm, estimate_service, repo, tracker, notifier


def test_run_agent_parses_prompt_creates_task_and_estimates(fake_stack) -> None:
    llm, estimate_service, repo, tracker, notifier = fake_stack
    service = AgentService(
        llm=llm,
        estimate_service=estimate_service,
        repository=repo,
        tracker=tracker,
        notifier=notifier,
    )

    result = service.run_agent("Implement OTA rollback, high priority")

    assert isinstance(result, AgentResult)
    assert result.task.id == "ISSUE_1"
    assert result.task.priority == Priority.HIGH
    assert result.task.estimate_hours == 8.0
    tracker.create.assert_called_once()
    repo.upsert.assert_called_once()
    estimate_service.estimate.assert_called_once()


def test_run_agent_emits_estimate_outlier_risk_flag(fake_stack) -> None:
    llm, estimate_service, repo, tracker, notifier = fake_stack
    estimate_service.estimate.return_value = EstimateResult(
        hours=40.0, confidence=0.5, reasoning="Way larger than past"
    )
    repo.historical_avg_hours.return_value = 8.0
    tracker.create.return_value = Task(
        id="ISSUE_2", title="X", status=TaskStatus.BACKLOG, project="ota",
        priority=Priority.HIGH, estimate_hours=40.0,
        created_at=_now(), updated_at=_now(),
    )

    service = AgentService(
        llm=llm, estimate_service=estimate_service,
        repository=repo, tracker=tracker, notifier=notifier,
    )
    result = service.run_agent("Some huge task")

    assert any(rf.kind == "estimate_outlier" for rf in result.risk_flags)
    notifier.send.assert_called_once()
    sent_message = notifier.send.call_args[0][0]
    assert "estimate_outlier" not in sent_message  # message is human text, not the kind
    assert "40.0" in sent_message or "40" in sent_message
