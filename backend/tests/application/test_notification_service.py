from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

from app.application.notification_service import NotificationService
from app.domain.entities import NotificationEvent


def test_dispatch_formats_via_llm_and_sends() -> None:
    llm = MagicMock()
    llm.complete.return_value = "3 tasks are overdue: A, B, C."
    notifier = MagicMock()
    service = NotificationService(llm=llm, notifier=notifier)

    event = NotificationEvent(
        kind="overdue",
        payload={"task_titles": ["A", "B", "C"]},
        scheduled_at=datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc),
    )
    service.dispatch(event)

    llm.complete.assert_called_once()
    notifier.send.assert_called_once_with("3 tasks are overdue: A, B, C.")
