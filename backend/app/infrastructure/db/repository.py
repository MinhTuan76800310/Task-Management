from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.orm import sessionmaker

from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.infrastructure.db.models import TaskRow
from app.infrastructure.db.session import init_db, make_engine

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def to_task(row: TaskRow) -> Task:
    return Task(
        id=row.id,
        title=row.title,
        description=row.description,
        status=TaskStatus(row.status),
        project=row.project,
        priority=Priority(row.priority),
        estimate_hours=row.estimate_hours,
        actual_hours=row.actual_hours,
        due_date=__import__("datetime").date.fromisoformat(row.due_date) if row.due_date else None,
        labels=row.labels or [],
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class LocalTaskRepository:
    def __init__(self, db_path: str) -> None:
        init_db(db_path)
        self._session_factory = sessionmaker(bind=make_engine(db_path), expire_on_commit=False)

    def _session(self) -> "Session":
        return self._session_factory()

    def get(self, task_id: str) -> Task | None:
        with self._session() as s:
            row = s.get(TaskRow, task_id)
            return to_task(row) if row else None

    def list_all(self) -> list[Task]:
        with self._session() as s:
            return [to_task(r) for r in s.query(TaskRow).all()]

    def upsert(self, task: Task) -> None:
        from datetime import date as _date
        with self._session() as s:
            row = s.get(TaskRow, task.id)
            due = task.due_date.isoformat() if isinstance(task.due_date, _date) else task.due_date
            if row is None:
                row = TaskRow(id=task.id)
                s.add(row)
            row.title = task.title
            row.description = task.description
            row.status = task.status.value
            row.project = task.project
            row.priority = task.priority.value
            row.estimate_hours = task.estimate_hours
            row.actual_hours = task.actual_hours
            row.due_date = due
            row.labels = task.labels
            row.created_at = task.created_at
            row.updated_at = task.updated_at
            s.commit()

    def historical_avg_hours(self, project: str) -> float:
        with self._session() as s:
            hours = [
                r.actual_hours
                for r in s.query(TaskRow).filter(TaskRow.project == project).all()
                if r.actual_hours is not None
            ]
            return sum(hours) / len(hours) if hours else 0.0