from __future__ import annotations

from datetime import datetime

from app.domain.entities import Task


def is_wip_exceeded(in_progress_count: int, limit: int) -> bool:
    return in_progress_count > limit


def is_stale(task: Task, now: datetime, days: int) -> bool:
    return (now - task.updated_at).days >= days


def is_overdue(task: Task, now: datetime) -> bool:
    if task.due_date is None:
        return False
    return task.due_date < now.date()


def is_estimate_outlier(estimate_hours: float, historical_avg_hours: float, threshold: float = 3.0) -> bool:
    if historical_avg_hours <= 0:
        return False
    return estimate_hours >= historical_avg_hours * threshold
