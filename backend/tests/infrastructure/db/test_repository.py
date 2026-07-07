from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.infrastructure.db.repository import LocalTaskRepository, init_db


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def test_init_db_creates_file(tmp_path: Path) -> None:
    db_path = str(tmp_path / "test.db")
    init_db(db_path)
    assert Path(db_path).exists()


def test_upsert_and_get_round_trip(tmp_path: Path) -> None:
    db_path = str(tmp_path / "test.db")
    init_db(db_path)
    repo = LocalTaskRepository(db_path)
    task = Task(
        id="gh_1",
        title="Fix rollback",
        status=TaskStatus.IN_PROGRESS,
        project="ota",
        priority=Priority.HIGH,
        estimate_hours=4.0,
        actual_hours=2.5,
        created_at=_now(),
        updated_at=_now(),
    )
    repo.upsert(task)

    fetched = repo.get("gh_1")
    assert fetched is not None
    assert fetched.title == "Fix rollback"
    assert fetched.estimate_hours == 4.0
    assert fetched.status == TaskStatus.IN_PROGRESS


def test_list_all_returns_inserted(tmp_path: Path) -> None:
    db_path = str(tmp_path / "test.db")
    init_db(db_path)
    repo = LocalTaskRepository(db_path)
    repo.upsert(
        Task(
            id="a",
            title="Task A",
            status=TaskStatus.BACKLOG,
            project="ota",
            priority=Priority.MEDIUM,
            created_at=_now(),
            updated_at=_now(),
        )
    )
    repo.upsert(
        Task(
            id="b",
            title="Task B",
            status=TaskStatus.DONE,
            project="gtm",
            priority=Priority.LOW,
            created_at=_now(),
            updated_at=_now(),
        )
    )

    tasks = repo.list_all()
    assert {t.id for t in tasks} == {"a", "b"}


def test_historical_avg_hours_computes_correctly(tmp_path: Path) -> None:
    db_path = str(tmp_path / "test.db")
    init_db(db_path)
    repo = LocalTaskRepository(db_path)
    now = _now()
    for tid, hours in [("a", 4.0), ("b", 6.0), ("c", 8.0)]:
        repo.upsert(
            Task(
                id=tid,
                title=tid,
                status=TaskStatus.DONE,
                project="ota",
                priority=Priority.MEDIUM,
                actual_hours=hours,
                created_at=now,
                updated_at=now,
            )
        )

    avg = repo.historical_avg_hours("ota")
    assert avg == pytest.approx(6.0)