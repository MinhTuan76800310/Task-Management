from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from app.application.task_service import TaskService
from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def _task() -> Task:
    return Task(
        id="t1", title="x", status=TaskStatus.IN_PROGRESS,
        project="ota", priority=Priority.MEDIUM,
        created_at=_now(), updated_at=_now(),
    )


def test_update_status_writes_to_db_and_github() -> None:
    repo = MagicMock()
    repo.get.return_value = _task()
    tracker = MagicMock()
    notifier = MagicMock()
    service = TaskService(repository=repo, tracker=tracker, notifier=notifier)

    service.update_status("t1", TaskStatus.DONE)

    tracker.update_status.assert_called_once_with("t1", "done")
    repo.upsert.assert_called_once()
    notifier.send.assert_called_once()


def test_add_actual_hours_persists_value() -> None:
    repo = MagicMock()
    repo.get.return_value = _task()
    tracker = MagicMock()
    notifier = MagicMock()
    service = TaskService(repository=repo, tracker=tracker, notifier=notifier)

    service.add_actual_hours("t1", 3.0)

    repo.upsert.assert_called_once()
    persisted = repo.upsert.call_args[0][0]
    assert persisted.actual_hours == 3.0


def test_update_status_logs_warning_and_skips_upsert_when_task_missing() -> None:
    repo = MagicMock()
    repo.get.return_value = None
    tracker = MagicMock()
    notifier = MagicMock()
    service = TaskService(repository=repo, tracker=tracker, notifier=notifier)

    service.update_status("missing", TaskStatus.DONE)

    tracker.update_status.assert_called_once()
    repo.upsert.assert_not_called()
    notifier.send.assert_not_called()