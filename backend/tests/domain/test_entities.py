from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.domain.entities import RiskFlag, Task
from app.domain.enums import Priority, TaskStatus


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def test_task_requires_nonempty_title() -> None:
    with pytest.raises(ValidationError):
        Task(
            id="1",
            title="",
            status=TaskStatus.BACKLOG,
            project="ota",
            priority=Priority.MEDIUM,
            created_at=_now(),
            updated_at=_now(),
        )


def test_task_defaults() -> None:
    task = Task(
        id="1",
        title="Fix rollback bug",
        status=TaskStatus.BACKLOG,
        project="ota",
        priority=Priority.HIGH,
        created_at=_now(),
        updated_at=_now(),
    )
    assert task.description == ""
    assert task.estimate_hours is None
    assert task.labels == []


def test_task_rejects_negative_estimate() -> None:
    with pytest.raises(ValidationError):
        Task(
            id="1",
            title="Fix rollback bug",
            status=TaskStatus.BACKLOG,
            project="ota",
            priority=Priority.HIGH,
            estimate_hours=-1.0,
            created_at=_now(),
            updated_at=_now(),
        )


def test_risk_flag_construction() -> None:
    flag = RiskFlag(kind="overdue", severity="high", task_id="1", message="Task #1 is overdue")
    assert flag.kind == "overdue"
    assert flag.task_id == "1"