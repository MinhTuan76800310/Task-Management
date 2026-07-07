from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/status-breakdown")
def status_breakdown(request: Request) -> dict:
    container = request.app.state.container
    tasks = container.repository.list_all()
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"backlog": 0, "in_progress": 0, "done": 0, "validated": 0})
    for t in tasks:
        counts[t.project][t.status.value] += 1
    return dict(counts)


@router.get("/throughput")
def throughput(request: Request, weeks: int = 8) -> list[dict]:
    container = request.app.state.container
    tasks = container.repository.list_all()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(weeks=weeks)
    buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"done": 0, "validated": 0})
    for t in tasks:
        if t.updated_at < cutoff:
            continue
        if t.status.value in ("done", "validated"):
            bucket = t.updated_at.strftime("%Y-W%V")
            buckets[bucket][t.status.value] += 1
    return [{"week": k, **v} for k, v in sorted(buckets.items())]


@router.get("/wip-watchlist")
def wip_watchlist(request: Request) -> list[dict]:
    container = request.app.state.container
    risks = container.monitor_service.scan_risks()
    return [rf.model_dump() for rf in risks]


@router.get("/effort-accuracy")
def effort_accuracy(request: Request, days: int = 30) -> list[dict]:
    container = request.app.state.container
    tasks = container.repository.list_all()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    by_day: dict[str, list[float]] = {}
    for t in tasks:
        if t.updated_at < cutoff:
            continue
        key = t.updated_at.date().isoformat()
        by_day.setdefault(key, []).append(t.estimate_hours or 0.0)
    return [{"day": k, "avg_estimate_hours": sum(v) / len(v) if v else 0.0} for k, v in sorted(by_day.items())]