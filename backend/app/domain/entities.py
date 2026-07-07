from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.enums import Priority, TaskStatus


class Task(BaseModel):
    id: str
    title: str = Field(min_length=1)
    description: str = ""
    status: TaskStatus
    project: str = Field(min_length=1)
    priority: Priority
    estimate_hours: float | None = Field(default=None, ge=0)
    actual_hours: float | None = Field(default=None, ge=0)
    due_date: date | None = None
    labels: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    github_node_id: str | None = None


class RiskFlag(BaseModel):
    kind: Literal["stale", "overdue", "wip_exceeded", "estimate_outlier"]
    severity: Literal["low", "medium", "high"]
    task_id: str | None = None
    message: str


class NotificationEvent(BaseModel):
    kind: Literal["overdue", "risk", "daily_digest", "weekly_digest"]
    payload: dict
    scheduled_at: datetime