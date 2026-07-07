from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.container import Container


def start_scheduler(container: Container) -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        container.monitor_service.scan_risks,
        trigger=IntervalTrigger(minutes=container.settings.monitor_interval_minutes),
        id="monitor_scan_risks",
        replace_existing=True,
    )
    scheduler.add_job(
        container.digest_service.daily_digest,
        trigger=CronTrigger(hour=container.settings.daily_digest_hour, minute=0),
        id="digest_daily",
        replace_existing=True,
    )
    scheduler.add_job(
        container.digest_service.weekly_digest,
        trigger=CronTrigger(day_of_week="mon", hour=container.settings.daily_digest_hour, minute=0),
        id="digest_weekly",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler
