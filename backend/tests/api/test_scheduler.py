from __future__ import annotations

from unittest.mock import MagicMock

from app.scheduler import start_scheduler


def test_start_scheduler_registers_three_jobs() -> None:
    container = MagicMock()
    container.settings.monitor_interval_minutes = 5
    container.settings.daily_digest_hour = 9

    scheduler = start_scheduler(container)

    jobs = scheduler.get_jobs()
    assert len(jobs) == 3
    scheduler.shutdown(wait=False)
