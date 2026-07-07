from __future__ import annotations

from collections import Counter

from app.domain.ports import LanguageModel, Notifier, TaskRepository


class DigestService:
    def __init__(self, llm: LanguageModel, notifier: Notifier, repository: TaskRepository) -> None:
        self._llm = llm
        self._notifier = notifier
        self._repository = repository

    def daily_digest(self) -> str:
        tasks = self._repository.list_all()
        counts = Counter(t.status.value for t in tasks)
        system = "You write a short daily standup-style digest in English, 2-3 sentences."
        user = f"Task counts by status: {dict(counts)}"
        message = self._llm.complete(system, user)
        self._notifier.send(message)
        return message

    def weekly_digest(self) -> str:
        tasks = self._repository.list_all()
        by_project: dict[str, Counter] = {}
        for task in tasks:
            by_project.setdefault(task.project, Counter())[task.status.value] += 1
        system = "You write a short weekly retro-style digest in English, mentioning throughput per project, 2-4 sentences."
        user = f"Status breakdown by project: { {k: dict(v) for k, v in by_project.items()} }"
        message = self._llm.complete(system, user)
        self._notifier.send(message)
        return message
