from __future__ import annotations

from app.domain.entities import NotificationEvent
from app.domain.ports import LanguageModel, Notifier


class NotificationService:
    def __init__(self, llm: LanguageModel, notifier: Notifier) -> None:
        self._llm = llm
        self._notifier = notifier

    def dispatch(self, event: NotificationEvent) -> None:
        system = (
            "You compose short, clear notification messages in English for a personal "
            "task management assistant. One or two sentences maximum."
        )
        user = f"Event kind: {event.kind}\nDetails: {event.payload}"
        message = self._llm.complete(system, user)
        self._notifier.send(message)
