from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.domain.entities import Task
from app.domain.enums import TaskStatus
from app.domain.ports import Notifier, TaskRepository, TaskTracker

logger = logging.getLogger(__name__)


class TaskService:
    def __init__(self, repository: TaskRepository, tracker: TaskTracker, notifier: Notifier) -> None:
        self._repository = repository
        self._tracker = tracker
        self._notifier = notifier

    def update_status(self, task_id: str, new_status: TaskStatus) -> None:
        self._tracker.update_status(task_id, new_status.value)
        task = self._repository.get(task_id)
        if task is None:
            logger.warning("update_status: task %s not found in local mirror", task_id)
            return
        updated = task.model_copy(update={"status": new_status, "updated_at": datetime.now(timezone.utc)})
        self._repository.upsert(updated)
        self._notifier.send(f"Task '{task.title}' moved to {new_status.value}.")

    def add_actual_hours(self, task_id: str, hours: float) -> None:
        task = self._repository.get(task_id)
        if task is None:
            logger.warning("add_actual_hours: task %s not found in local mirror", task_id)
            return
        updated = task.model_copy(update={"actual_hours": hours, "updated_at": datetime.now(timezone.utc)})
        self._repository.upsert(updated)