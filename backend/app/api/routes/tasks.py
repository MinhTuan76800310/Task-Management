from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.domain.enums import TaskStatus

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class StatusUpdate(BaseModel):
    status: TaskStatus


@router.get("")
def list_tasks(request: Request, project: str | None = None) -> list[dict]:
    container = request.app.state.container
    tasks = container.repository.list_all()
    if project is not None:
        tasks = [t for t in tasks if t.project == project]
    return [t.model_dump(mode="json") for t in tasks]


@router.patch("/{task_id}/status")
def update_task_status(request: Request, task_id: str, body: StatusUpdate) -> dict:
    container = request.app.state.container
    container.task_service.update_status(task_id, body.status)
    return {"ok": True}