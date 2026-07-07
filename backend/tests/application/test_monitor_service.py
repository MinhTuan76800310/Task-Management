from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from app.application.monitor_service import MonitorService
from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.settings import Settings


def _settings(**overrides) -> Settings:
    base = dict(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="u", llm_api_key="k", llm_model="m",
        wip_limit=2, stale_days=7,
    )
    base.update(overrides)
    return Settings(**base)


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def test_scan_risks_detects_wip_exceeded() -> None:
    repo = MagicMock()
    repo.list_all.return_value = [
        Task(id="a", title="a", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
        Task(id="b", title="b", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
        Task(id="c", title="c", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
    ]
    notifier = MagicMock()
    service = MonitorService(repository=repo, notifier=notifier, settings=_settings())

    risks = service.scan_risks()

    assert any(r.kind == "wip_exceeded" for r in risks)
    assert notifier.send.call_count >= 1


def test_scan_risks_detects_stale_task() -> None:
    repo = MagicMock()
    stale_task = Task(
        id="s", title="stale", status=TaskStatus.IN_PROGRESS, project="ota",
        priority=Priority.MEDIUM, created_at=_now() - timedelta(days=10),
        updated_at=_now() - timedelta(days=10),
    )
    repo.list_all.return_value = [stale_task]
    notifier = MagicMock()
    service = MonitorService(repository=repo, notifier=notifier, settings=_settings())

    risks = service.scan_risks()

    assert any(r.kind == "stale" and r.task_id == "s" for r in risks)


def test_scan_risks_dedups_repeated_messages() -> None:
    repo = MagicMock()
    stale_task = Task(
        id="s", title="stale", status=TaskStatus.IN_PROGRESS, project="ota",
        priority=Priority.MEDIUM, created_at=_now() - timedelta(days=10),
        updated_at=_now() - timedelta(days=10),
    )
    repo.list_all.return_value = [stale_task]
    notifier = MagicMock()
    service = MonitorService(repository=repo, notifier=notifier, settings=_settings())

    service.scan_risks()
    service.scan_risks()

    assert notifier.send.call_count == 1