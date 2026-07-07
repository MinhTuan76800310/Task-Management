from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.domain.entities import Task


@runtime_checkable
class TaskRepository(Protocol):
    def get(self, task_id: str) -> Task | None: ...
    def list_all(self) -> list[Task]: ...
    def upsert(self, task: Task) -> None: ...
    def historical_avg_hours(self, project: str) -> float: ...


@runtime_checkable
class TaskTracker(Protocol):
    def create(self, task: Task) -> Task: ...
    def update_status(self, task_id: str, status: str) -> None: ...


@runtime_checkable
class Notifier(Protocol):
    def send(self, message: str, channel: str = "default") -> None: ...


@runtime_checkable
class LanguageModel(Protocol):
    def complete(self, system_prompt: str, user_prompt: str) -> str: ...


@runtime_checkable
class ExperienceStore(Protocol):
    def query_similar_tasks(self, title: str, description: str) -> list[dict]: ...


@runtime_checkable
class WebSearch(Protocol):
    def search(self, query: str) -> list[dict]: ...
