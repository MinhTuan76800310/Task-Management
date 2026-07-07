from __future__ import annotations

from datetime import datetime, timezone

from app.domain.entities import RiskFlag
from app.domain.enums import TaskStatus
from app.domain.ports import Notifier, TaskRepository
from app.domain.policies import is_overdue, is_stale, is_wip_exceeded
from app.settings import Settings


class MonitorService:
    def __init__(self, repository: TaskRepository, notifier: Notifier, settings: Settings) -> None:
        self._repository = repository
        self._notifier = notifier
        self._settings = settings

    def scan_risks(self) -> list[RiskFlag]:
        now = datetime.now(timezone.utc)
        tasks = self._repository.list_all()
        risks: list[RiskFlag] = []
        in_progress = [t for t in tasks if t.status == TaskStatus.IN_PROGRESS]
        if is_wip_exceeded(in_progress_count=len(in_progress), limit=self._settings.wip_limit):
            risks.append(RiskFlag(
                kind="wip_exceeded", severity="medium", task_id=None,
                message=f"WIP limit exceeded: {len(in_progress)} in progress (limit {self._settings.wip_limit}).",
            ))
        for task in in_progress:
            if is_stale(task, now=now, days=self._settings.stale_days):
                risks.append(RiskFlag(
                    kind="stale", severity="low", task_id=task.id,
                    message=f"Task '{task.title}' has been in progress for over {self._settings.stale_days} days.",
                ))
        for task in tasks:
            if is_overdue(task, now=now):
                risks.append(RiskFlag(
                    kind="overdue", severity="high", task_id=task.id,
                    message=f"Task '{task.title}' is past its due date.",
                ))
        for risk in risks:
            self._notifier.send(risk.message)
        return risks
