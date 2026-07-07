from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

from app.application.digest_service import DigestService
from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def test_daily_digest_sends_composed_message() -> None:
    llm = MagicMock()
    llm.complete.return_value = "Yesterday you completed 2 tasks. 3 remain in progress."
    notifier = MagicMock()
    repo = MagicMock()
    repo.list_all.return_value = [
        Task(id="a", title="a", status=TaskStatus.DONE, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
        Task(id="b", title="b", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
    ]
    service = DigestService(llm=llm, notifier=notifier, repository=repo)

    result = service.daily_digest()

    assert result == "Yesterday you completed 2 tasks. 3 remain in progress."
    notifier.send.assert_called_once_with(result)


def test_weekly_digest_sends_composed_message() -> None:
    llm = MagicMock()
    llm.complete.return_value = "This week: 5 done, throughput steady across ota and gtm."
    notifier = MagicMock()
    repo = MagicMock()
    repo.list_all.return_value = []
    service = DigestService(llm=llm, notifier=notifier, repository=repo)

    result = service.weekly_digest()

    assert "throughput" in result
    notifier.send.assert_called_once_with(result)
