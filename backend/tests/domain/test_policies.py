from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.domain.policies import (
    is_estimate_outlier,
    is_overdue,
    is_stale,
    is_wip_exceeded,
)


def _task(**overrides) -> Task:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    defaults = dict(
        id="1",
        title="Sample task",
        status=TaskStatus.IN_PROGRESS,
        project="ota",
        priority=Priority.MEDIUM,
        created_at=now,
        updated_at=now,
    )
    defaults.update(overrides)
    return Task(**defaults)


def test_is_wip_exceeded_true_when_over_limit() -> None:
    assert is_wip_exceeded(in_progress_count=6, limit=5) is True


def test_is_wip_exceeded_false_when_at_limit() -> None:
    assert is_wip_exceeded(in_progress_count=5, limit=5) is False


def test_is_stale_true_when_updated_long_ago() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(updated_at=now - timedelta(days=10))
    assert is_stale(task, now=now, days=7) is True


def test_is_stale_false_when_recently_updated() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(updated_at=now - timedelta(days=1))
    assert is_stale(task, now=now, days=7) is False


def test_is_overdue_true_when_due_date_passed() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(due_date=date(2026, 7, 1))
    assert is_overdue(task, now=now) is True


def test_is_overdue_false_when_no_due_date() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(due_date=None)
    assert is_overdue(task, now=now) is False


def test_is_estimate_outlier_true_when_above_threshold() -> None:
    assert is_estimate_outlier(estimate_hours=30.0, historical_avg_hours=8.0, threshold=3.0) is True


def test_is_estimate_outlier_false_when_within_threshold() -> None:
    assert is_estimate_outlier(estimate_hours=10.0, historical_avg_hours=8.0, threshold=3.0) is False


def test_is_estimate_outlier_false_when_no_history() -> None:
    assert is_estimate_outlier(estimate_hours=30.0, historical_avg_hours=0.0, threshold=3.0) is False
