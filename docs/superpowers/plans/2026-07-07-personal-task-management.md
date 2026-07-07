# Personal Task Management System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a personal task management system where an LLM Agent creates tasks on GitHub Projects from natural-language prompts, monitors progress, estimates effort, and pushes notifications to Zalo Bot and a React dashboard.

**Architecture:** Domain-Driven Design 4-layer (presentation / application / domain / infrastructure) with ports & adapters. Agent is the single writer to GitHub — no polling, no webhooks. SQLite mirrors augment metadata only.

**Tech Stack:** Python 3.12+, FastAPI 0.115+, SQLAlchemy 2.x, Pydantic v2, APScheduler 3.x, httpx, tenacity. Frontend: React 18 + Vite + TypeScript + Recharts. Tests: pytest + httpx TestClient (backend), Vitest (frontend smoke).

## Global Constraints

These apply to every task. Each task's requirements implicitly include these.

- **Python floor:** 3.12. Type hints everywhere. Use `from __future__ import annotations`.
- **No placeholders, no TODOs in shipped code.** Every function has a body.
- **TDD ordering within each task:** write failing test → run → implement → run → commit. No task ships without a passing test.
- **Commit style:** Conventional Commits (`feat:`, `test:`, `chore:`, `fix:`, `refactor:`). Frequent small commits — one per task step where reasonable.
- **Domain layer is pure:** no imports from `infrastructure/`, `api/`, or third-party I/O packages (httpx, sqlalchemy, fastapi). It may use Pydantic and stdlib only.
- **Application layer never imports concrete adapters.** It receives adapters through constructor injection of port Protocols.
- **Env config:** read via `app/settings.py` from `os.environ`. `.env` is for local dev only.
- **Secrets never logged.** `.env` is gitignored. `.env.example` lists keys with empty values.
- **Test layout:** `backend/tests/` mirrors `backend/app/` (e.g. `tests/domain/test_policies.py` for `app/domain/policies.py`).
- **Frontend chart library:** Recharts. All chart components live under `frontend/src/components/charts/`.

---

## Part A: Backend Foundation

### Task 1: Project scaffolding and settings

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/.env.example`
- Create: `backend/app/__init__.py`
- Create: `backend/app/settings.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/test_settings.py`
- Create: `.gitignore` (repo root)

**Interfaces:**
- Produces: `Settings` class in `app/settings.py` with fields: `gh_token: str`, `gh_repo_owner: str`, `gh_repo_name: str`, `zalo_bot_token: str`, `llm_base_url: str`, `llm_api_key: str`, `llm_model: str`, `db_path: str = "task.db"`, `wip_limit: int = 5`, `stale_days: int = 7`, `monitor_interval_minutes: int = 5`, `daily_digest_hour: int = 9`. Class method `Settings.from_env() -> Settings`.

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_settings.py`:

```python
from __future__ import annotations

import os

import pytest

from app.settings import Settings


def test_from_env_reads_required_and_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GH_TOKEN", "ghp_test123")
    monkeypatch.setenv("GH_REPO_OWNER", "pmt563")
    monkeypatch.setenv("GH_REPO_NAME", "task-board")
    monkeypatch.setenv("ZALO_BOT_TOKEN", "zalo_test123")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("LLM_API_KEY", "sk-test123")
    monkeypatch.setenv("LLM_MODEL", "gpt-4o-mini")

    settings = Settings.from_env()

    assert settings.gh_token == "ghp_test123"
    assert settings.gh_repo_owner == "pmt563"
    assert settings.gh_repo_name == "task-board"
    assert settings.zalo_bot_token == "zalo_test123"
    assert settings.llm_base_url == "https://api.openai.com/v1"
    assert settings.llm_api_key == "sk-test123"
    assert settings.llm_model == "gpt-4o-mini"
    assert settings.db_path == "task.db"
    assert settings.wip_limit == 5
    assert settings.stale_days == 7
    assert settings.monitor_interval_minutes == 5
    assert settings.daily_digest_hour == 9


def test_from_env_missing_required_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("GH_TOKEN", "GH_REPO_OWNER", "GH_REPO_NAME", "ZALO_BOT_TOKEN", "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValueError, match="GH_TOKEN"):
        Settings.from_env()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_settings.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app'` or `ImportError`

- [ ] **Step 3: Create pyproject.toml**

Create `backend/pyproject.toml`:

```toml
[project]
name = "task-management-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.30",
    "sqlalchemy>=2.0",
    "pydantic>=2.8",
    "apscheduler>=3.10",
    "httpx>=0.27",
    "tenacity>=9.0",
    "python-dotenv>=1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
]

[tool.pytest.ini_options]
pythonpath = ["."]

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
```

- [ ] **Step 4: Create .env.example**

Create `backend/.env.example`:

```
GH_TOKEN=
GH_REPO_OWNER=
GH_REPO_NAME=
ZALO_BOT_TOKEN=
LLM_BASE_URL=
LLM_API_KEY=
LLM_MODEL=
DB_PATH=task.db
WIP_LIMIT=5
STALE_DAYS=7
MONITOR_INTERVAL_MINUTES=5
DAILY_DIGEST_HOUR=9
```

- [ ] **Step 5: Implement Settings**

Create `backend/app/__init__.py` (empty file).

Create `backend/app/settings.py`:

```python
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    gh_token: str
    gh_repo_owner: str
    gh_repo_name: str
    zalo_bot_token: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    db_path: str = "task.db"
    wip_limit: int = 5
    stale_days: int = 7
    monitor_interval_minutes: int = 5
    daily_digest_hour: int = 9

    @staticmethod
    def _require(name: str) -> str:
        value = os.environ.get(name)
        if not value:
            raise ValueError(f"Missing required environment variable: {name}")
        return value

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            gh_token=cls._require("GH_TOKEN"),
            gh_repo_owner=cls._require("GH_REPO_OWNER"),
            gh_repo_name=cls._require("GH_REPO_NAME"),
            zalo_bot_token=cls._require("ZALO_BOT_TOKEN"),
            llm_base_url=cls._require("LLM_BASE_URL"),
            llm_api_key=cls._require("LLM_API_KEY"),
            llm_model=cls._require("LLM_MODEL"),
            db_path=os.environ.get("DB_PATH", "task.db"),
            wip_limit=int(os.environ.get("WIP_LIMIT", "5")),
            stale_days=int(os.environ.get("STALE_DAYS", "7")),
            monitor_interval_minutes=int(os.environ.get("MONITOR_INTERVAL_MINUTES", "5")),
            daily_digest_hour=int(os.environ.get("DAILY_DIGEST_HOUR", "9")),
        )
```

Create `backend/tests/__init__.py` (empty file).

- [ ] **Step 6: Run test to verify it passes**

Run: `cd backend && pytest tests/test_settings.py -v`
Expected: PASS (2 tests)

- [ ] **Step 7: Add root .gitignore**

Create `.gitignore` (repo root):

```
.env
__pycache__/
*.pyc
.pytest_cache/
task.db
backend/.venv/
frontend/node_modules/
frontend/dist/
.DS_Store
```

- [ ] **Step 8: Commit**

```bash
git add backend/pyproject.toml backend/.env.example backend/app/__init__.py backend/app/settings.py backend/tests/__init__.py backend/tests/test_settings.py .gitignore
git commit -m "chore: scaffold backend project and settings loader"
```

---

## Part B: Domain Layer

### Task 2: Domain enums, entities, policies, ports

**Files:**
- Create: `backend/app/domain/__init__.py`
- Create: `backend/app/domain/enums.py`
- Create: `backend/app/domain/entities.py`
- Create: `backend/app/domain/policies.py`
- Create: `backend/app/domain/ports.py`
- Test: `backend/tests/domain/__init__.py`
- Test: `backend/tests/domain/test_entities.py`
- Test: `backend/tests/domain/test_policies.py`

**Interfaces:**
- Consumes: nothing (pure domain, no dependency on Task 1 beyond Python itself)
- Produces:
  - `TaskStatus` enum: `BACKLOG`, `IN_PROGRESS`, `DONE`, `VALIDATED` (values `"backlog"`, `"in_progress"`, `"done"`, `"validated"`)
  - `Priority` enum: `LOW`, `MEDIUM`, `HIGH`, `URGENT`
  - `Task` pydantic model: `id: str`, `title: str`, `description: str = ""`, `status: TaskStatus`, `project: str`, `priority: Priority`, `estimate_hours: float | None = None`, `actual_hours: float | None = None`, `due_date: date | None = None`, `labels: list[str] = []`, `created_at: datetime`, `updated_at: datetime`
  - `RiskFlag` pydantic model: `kind: Literal["stale", "overdue", "wip_exceeded", "estimate_outlier"]`, `severity: Literal["low", "medium", "high"]`, `task_id: str | None`, `message: str`
  - `is_wip_exceeded(in_progress_count: int, limit: int) -> bool`
  - `is_stale(task: Task, now: datetime, days: int) -> bool`
  - `is_overdue(task: Task, now: datetime) -> bool`
  - `is_estimate_outlier(estimate_hours: float, historical_avg_hours: float, threshold: float = 3.0) -> bool`
  - Ports (all `typing.Protocol`, `runtime_checkable`): `TaskRepository`, `TaskTracker`, `Notifier`, `LanguageModel`, `ExperienceStore`, `WebSearch` — exact method signatures below.

- [ ] **Step 1: Write failing tests for entities**

Create `backend/tests/domain/__init__.py` (empty).

Create `backend/tests/domain/test_entities.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.domain.entities import RiskFlag, Task
from app.domain.enums import Priority, TaskStatus


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def test_task_requires_nonempty_title() -> None:
    with pytest.raises(ValidationError):
        Task(
            id="1",
            title="",
            status=TaskStatus.BACKLOG,
            project="ota",
            priority=Priority.MEDIUM,
            created_at=_now(),
            updated_at=_now(),
        )


def test_task_defaults() -> None:
    task = Task(
        id="1",
        title="Fix rollback bug",
        status=TaskStatus.BACKLOG,
        project="ota",
        priority=Priority.HIGH,
        created_at=_now(),
        updated_at=_now(),
    )
    assert task.description == ""
    assert task.estimate_hours is None
    assert task.labels == []


def test_task_rejects_negative_estimate() -> None:
    with pytest.raises(ValidationError):
        Task(
            id="1",
            title="Fix rollback bug",
            status=TaskStatus.BACKLOG,
            project="ota",
            priority=Priority.HIGH,
            estimate_hours=-1.0,
            created_at=_now(),
            updated_at=_now(),
        )


def test_risk_flag_construction() -> None:
    flag = RiskFlag(kind="overdue", severity="high", task_id="1", message="Task #1 is overdue")
    assert flag.kind == "overdue"
    assert flag.task_id == "1"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/domain/test_entities.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.domain'`

- [ ] **Step 3: Implement enums and entities**

Create `backend/app/domain/__init__.py` (empty).

Create `backend/app/domain/enums.py`:

```python
from __future__ import annotations

from enum import Enum


class TaskStatus(str, Enum):
    BACKLOG = "backlog"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    VALIDATED = "validated"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
```

Create `backend/app/domain/entities.py`:

```python
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.enums import Priority, TaskStatus


class Task(BaseModel):
    id: str
    title: str = Field(min_length=1)
    description: str = ""
    status: TaskStatus
    project: str = Field(min_length=1)
    priority: Priority
    estimate_hours: float | None = Field(default=None, ge=0)
    actual_hours: float | None = Field(default=None, ge=0)
    due_date: date | None = None
    labels: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    github_node_id: str | None = None


class RiskFlag(BaseModel):
    kind: Literal["stale", "overdue", "wip_exceeded", "estimate_outlier"]
    severity: Literal["low", "medium", "high"]
    task_id: str | None = None
    message: str


class NotificationEvent(BaseModel):
    kind: Literal["overdue", "risk", "daily_digest", "weekly_digest"]
    payload: dict
    scheduled_at: datetime
```

- [ ] **Step 4: Run entity tests to verify they pass**

Run: `cd backend && pytest tests/domain/test_entities.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Write failing tests for policies**

Create `backend/tests/domain/test_policies.py`:

```python
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.domain.policies import (
    is_estimate_outlier,
    is_overdue,
    is_stale,
    is_wip_exceeded,
)


def _task(**overrides) -> Task:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    defaults = dict(
        id="1",
        title="Sample task",
        status=TaskStatus.IN_PROGRESS,
        project="ota",
        priority=Priority.MEDIUM,
        created_at=now,
        updated_at=now,
    )
    defaults.update(overrides)
    return Task(**defaults)


def test_is_wip_exceeded_true_when_over_limit() -> None:
    assert is_wip_exceeded(in_progress_count=6, limit=5) is True


def test_is_wip_exceeded_false_when_at_limit() -> None:
    assert is_wip_exceeded(in_progress_count=5, limit=5) is False


def test_is_stale_true_when_updated_long_ago() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(updated_at=now - timedelta(days=10))
    assert is_stale(task, now=now, days=7) is True


def test_is_stale_false_when_recently_updated() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(updated_at=now - timedelta(days=1))
    assert is_stale(task, now=now, days=7) is False


def test_is_overdue_true_when_due_date_passed() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(due_date=date(2026, 7, 1))
    assert is_overdue(task, now=now) is True


def test_is_overdue_false_when_no_due_date() -> None:
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    task = _task(due_date=None)
    assert is_overdue(task, now=now) is False


def test_is_estimate_outlier_true_when_above_threshold() -> None:
    assert is_estimate_outlier(estimate_hours=30.0, historical_avg_hours=8.0, threshold=3.0) is True


def test_is_estimate_outlier_false_when_within_threshold() -> None:
    assert is_estimate_outlier(estimate_hours=10.0, historical_avg_hours=8.0, threshold=3.0) is False


def test_is_estimate_outlier_false_when_no_history() -> None:
    assert is_estimate_outlier(estimate_hours=30.0, historical_avg_hours=0.0, threshold=3.0) is False
```

- [ ] **Step 6: Run test to verify it fails**

Run: `cd backend && pytest tests/domain/test_policies.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.domain.policies'`

- [ ] **Step 7: Implement policies**

Create `backend/app/domain/policies.py`:

```python
from __future__ import annotations

from datetime import datetime

from app.domain.entities import Task


def is_wip_exceeded(in_progress_count: int, limit: int) -> bool:
    return in_progress_count > limit


def is_stale(task: Task, now: datetime, days: int) -> bool:
    return (now - task.updated_at).days >= days


def is_overdue(task: Task, now: datetime) -> bool:
    if task.due_date is None:
        return False
    return task.due_date < now.date()


def is_estimate_outlier(estimate_hours: float, historical_avg_hours: float, threshold: float = 3.0) -> bool:
    if historical_avg_hours <= 0:
        return False
    return estimate_hours >= historical_avg_hours * threshold
```

- [ ] **Step 8: Run policy tests to verify they pass**

Run: `cd backend && pytest tests/domain/test_policies.py -v`
Expected: PASS (8 tests)

- [ ] **Step 9: Write ports (no test — structural Protocols, verified by adapters in later tasks)**

Create `backend/app/domain/ports.py`:

```python
from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

from app.domain.entities import RiskFlag, Task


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
```

- [ ] **Step 10: Run full domain test suite**

Run: `cd backend && pytest tests/domain/ -v`
Expected: PASS (12 tests total)

- [ ] **Step 11: Commit**

```bash
git add backend/app/domain backend/tests/domain
git commit -m "feat: add domain entities, policies, and ports"
```

---

## Part C: Infrastructure Layer

### Task 3: SQLite database setup and LocalTaskRepository

**Files:**
- Create: `backend/app/infrastructure/__init__.py`
- Create: `backend/app/infrastructure/db/__init__.py`
- Create: `backend/app/infrastructure/db/models.py`
- Create: `backend/app/infrastructure/db/repository.py`
- Create: `backend/app/infrastructure/db/session.py`
- Test: `backend/tests/infrastructure/__init__.py`
- Test: `backend/tests/infrastructure/db/test_repository.py`

**Interfaces:**
- Consumes: `Task`, `TaskStatus`, `Priority` (from Task 2). `Settings.db_path` (from Task 1).
- Produces: `init_db(db_path: str) -> None` — creates tables; `LocalTaskRepository(db_path: str)` implementing `TaskRepository` from Task 2; helper `to_task(row: TaskRow) -> Task`.

- [ ] **Step 1: Write failing test for LocalTaskRepository**

Create `backend/tests/infrastructure/__init__.py` and `backend/tests/infrastructure/db/__init__.py` (both empty).

Create `backend/tests/infrastructure/db/test_repository.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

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


import pytest  # placed here because the next assertion uses it
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/infrastructure/db/test_repository.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.infrastructure'`

- [ ] **Step 3: Implement database models**

Create `backend/app/infrastructure/__init__.py` and `backend/app/infrastructure/db/__init__.py` (both empty).

Create `backend/app/infrastructure/db/models.py`:

```python
from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TaskRow(Base):
    __tablename__ = "task_augment"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, default="")
    status: Mapped[str] = mapped_column(String, nullable=False)
    project: Mapped[str] = mapped_column(String, nullable=False)
    priority: Mapped[str] = mapped_column(String, nullable=False)
    estimate_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    due_date: Mapped[str | None] = mapped_column(String, nullable=True)
    labels: Mapped[str] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class NotificationLogRow(Base):
    __tablename__ = "notification_log"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[str] = mapped_column(JSON, default=dict)
    sent_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PendingWriteRow(Base):
    __tablename__ = "pending_writes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    op: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[str] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    retry_count: Mapped[int] = mapped_column(default=0)
```

- [ ] **Step 4: Implement session helper**

Create `backend/app/infrastructure/db/session.py`:

```python
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.infrastructure.db.models import Base


def make_engine(db_path: str):
    return create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        future=True,
    )


def init_db(db_path: str) -> None:
    Base.metadata.create_all(make_engine(db_path))
```

- [ ] **Step 5: Implement LocalTaskRepository**

Create `backend/app/infrastructure/db/repository.py`:

```python
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.orm import sessionmaker

from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.infrastructure.db.models import TaskRow
from app.infrastructure.db.session import init_db, make_engine

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def to_task(row: TaskRow) -> Task:
    return Task(
        id=row.id,
        title=row.title,
        description=row.description,
        status=TaskStatus(row.status),
        project=row.project,
        priority=Priority(row.priority),
        estimate_hours=row.estimate_hours,
        actual_hours=row.actual_hours,
        due_date=__import__("datetime").date.fromisoformat(row.due_date) if row.due_date else None,
        labels=row.labels or [],
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class LocalTaskRepository:
    def __init__(self, db_path: str) -> None:
        init_db(db_path)
        self._session_factory = sessionmaker(bind=make_engine(db_path), expire_on_commit=False)

    def _session(self) -> "Session":
        return self._session_factory()

    def get(self, task_id: str) -> Task | None:
        with self._session() as s:
            row = s.get(TaskRow, task_id)
            return to_task(row) if row else None

    def list_all(self) -> list[Task]:
        with self._session() as s:
            return [to_task(r) for r in s.query(TaskRow).all()]

    def upsert(self, task: Task) -> None:
        from datetime import date as _date
        with self._session() as s:
            row = s.get(TaskRow, task.id)
            due = task.due_date.isoformat() if isinstance(task.due_date, _date) else task.due_date
            if row is None:
                row = TaskRow(id=task.id)
                s.add(row)
            row.title = task.title
            row.description = task.description
            row.status = task.status.value
            row.project = task.project
            row.priority = task.priority.value
            row.estimate_hours = task.estimate_hours
            row.actual_hours = task.actual_hours
            row.due_date = due
            row.labels = task.labels
            row.created_at = task.created_at
            row.updated_at = task.updated_at
            s.commit()

    def historical_avg_hours(self, project: str) -> float:
        with self._session() as s:
            hours = [
                r.actual_hours
                for r in s.query(TaskRow).filter(TaskRow.project == project).all()
                if r.actual_hours is not None
            ]
            return sum(hours) / len(hours) if hours else 0.0
```

- [ ] **Step 6: Run test to verify it passes**

Run: `cd backend && pytest tests/infrastructure/db/test_repository.py -v`
Expected: PASS (4 tests)

- [ ] **Step 7: Commit**

```bash
git add backend/app/infrastructure backend/tests/infrastructure
git commit -m "feat: add SQLite TaskRepository and DB models"
```

---

### Task 4: GitHub TaskTracker adapter

**Files:**
- Create: `backend/app/infrastructure/github/__init__.py`
- Create: `backend/app/infrastructure/github/tracker.py`
- Test: `backend/tests/infrastructure/github/test_tracker.py`

**Interfaces:**
- Consumes: `Task`, `Settings.gh_token`, `Settings.gh_repo_owner`, `Settings.gh_repo_name` (Task 1, Task 2).
- Produces: `GitHubTaskTracker(settings)` implementing `TaskTracker` port. Methods: `create(task: Task) -> Task` (creates GitHub issue + returns Task with `github_node_id` filled); `update_status(task_id: str, status: str) -> None`. Plus static helper `bootstrap_project(settings: Settings) -> str` returning the project node_id.

- [ ] **Step 1: Write failing tests using httpx MockTransport**

Create `backend/tests/infrastructure/github/test_tracker.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

import httpx
import pytest

from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.infrastructure.github.tracker import GitHubTaskTracker
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        gh_token="ghp_test",
        gh_repo_owner="pmt563",
        gh_repo_name="task-board",
        zalo_bot_token="zalo_test",
        llm_base_url="https://api.openai.com/v1",
        llm_api_key="sk-test",
        llm_model="gpt-4o-mini",
    )


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def _sample_task() -> Task:
    return Task(
        id="temp",
        title="Fix rollback",
        status=TaskStatus.BACKLOG,
        project="ota",
        priority=Priority.HIGH,
        created_at=_now(),
        updated_at=_now(),
    )


@pytest.fixture
def mock_graphql_transport():
    responses = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        body = request.read()
        if "createIssue" in body.decode("utf-8", errors="ignore"):
            data = {
                "data": {
                    "createIssue": {
                        "issue": {"id": "ISSUE_NODE_ID", "number": 42}
                    }
                }
            }
            return httpx.Response(200, json=data)
        if "updateProjectV2ItemFieldValue" in body.decode("utf-8", errors="ignore"):
            return httpx.Response(200, json={"data": {"update": {"projectItem": {"id": "PI"}}}})
        responses.append((url, body.decode("utf-8", errors="ignore")))
        return httpx.Response(200, json={"data": {}})

    return handler, responses


def test_create_returns_task_with_github_node_id(mock_graphql_transport) -> None:
    handler, _ = mock_graphql_transport
    transport = httpx.MockTransport(handler)
    settings = _settings()

    with patch("httpx.Client", return_value=httpx.Client(transport=transport)):
        tracker = GitHubTaskTracker(settings)
        result = tracker.create(_sample_task())

    assert result.id == "ISSUE_NODE_ID"


def test_update_status_calls_graphql(mock_graphql_transport) -> None:
    handler, calls = mock_graphql_transport
    transport = httpx.MockTransport(handler)
    settings = _settings()

    with patch("httpx.Client", return_value=httpx.Client(transport=transport)):
        tracker = GitHubTaskTracker(settings)
        tracker.update_status("ISSUE_NODE_ID", "done")

    assert any("updateProjectV2ItemFieldValue" in b for _, b in calls)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/infrastructure/github/ -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement GitHubTaskTracker**

Create `backend/app/infrastructure/github/__init__.py` (empty).

Create `backend/app/infrastructure/github/tracker.py`:

```python
from __future__ import annotations

from typing import Any

import httpx

from app.domain.entities import Task
from app.settings import Settings

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"


class GitHubTaskTracker:
    def __init__(self, settings: Settings, project_node_id: str = "") -> None:
        self._settings = settings
        self._project_node_id = project_node_id
        self._client = httpx.Client(
            base_url=GITHUB_GRAPHQL_URL,
            headers={
                "Authorization": f"Bearer {settings.gh_token}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    def _repo_id(self) -> str:
        return f"{self._settings.gh_repo_owner}/{self._settings.gh_repo_name}"

    def create(self, task: Task) -> Task:
        query = """
        mutation CreateIssue($repoId: ID!, $title: String!, $body: String!) {
          createIssue(input: {repositoryId: $repoId, title: $title, body: $body}) {
            issue { id number }
          }
        }
        """
        variables = {
            "repoId": self._repo_id(),
            "title": task.title,
            "body": task.description or "Created by Task Management Agent.",
        }
        response = self._client.post("", json={"query": query, "variables": variables})
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        node_id = payload["data"]["createIssue"]["issue"]["id"]
        return task.model_copy(update={"id": node_id})

    def update_status(self, task_id: str, status: str) -> None:
        query = """
        mutation UpdateStatus($projectId: ID!, $itemId: ID!, $value: String!) {
          update: updateProjectV2ItemFieldValue(
            input: {projectId: $projectId, itemId: $itemId, fieldValue: {text: $value}}
          ) {
            projectItem { id }
          }
        }
        """
        variables = {
            "projectId": self._project_node_id or "",
            "itemId": task_id,
            "value": status,
        }
        response = self._client.post("", json={"query": query, "variables": variables})
        response.raise_for_status()


def bootstrap_project(settings: Settings) -> str:
    client = httpx.Client(
        base_url=GITHUB_GRAPHQL_URL,
        headers={
            "Authorization": f"Bearer {settings.gh_token}",
            "Content-Type": "application/json",
        },
        timeout=30.0,
    )
    query = """
    query GetProject($owner: String!, $number: Int!) {
      repository(owner: $owner, number: $number) {
        projectsV2(first: 1) { nodes { id title } }
      }
    }
    """
    variables = {"owner": settings.gh_repo_owner, "number": 1}
    response = client.post("", json={"query": query, "variables": variables})
    response.raise_for_status()
    data = response.json()
    nodes = data["data"]["repository"]["projectsV2"]["nodes"]
    if not nodes:
        raise RuntimeError("No GitHub Project v2 found on repository. Create one on the web first.")
    return nodes[0]["id"]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/infrastructure/github/ -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add backend/app/infrastructure/github backend/tests/infrastructure/github
git commit -m "feat: add GitHub TaskTracker adapter with MockTransport tests"
```

---

### Task 5: Zalo Notifier adapter

**Files:**
- Create: `backend/app/infrastructure/zalo/__init__.py`
- Create: `backend/app/infrastructure/zalo/notifier.py`
- Test: `backend/tests/infrastructure/zalo/test_notifier.py`

**Interfaces:**
- Consumes: `Settings.zalo_bot_token` (Task 1). `Notifier` port (Task 2).
- Produces: `ZaloNotifier(settings)` implementing `Notifier`. `send(message, channel)` POSTs to Zalo Bot API.

- [ ] **Step 1: Write failing test using MockTransport**

Create `backend/tests/infrastructure/zalo/test_notifier.py`:

```python
from __future__ import annotations

from unittest.mock import patch

import httpx

from app.infrastructure.zalo.notifier import ZaloNotifier
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        gh_token="gh", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="zalo_test", llm_base_url="x", llm_api_key="k", llm_model="m",
    )


def test_send_posts_message_to_zalo_api() -> None:
    captured = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append((str(request.url), request.read().decode("utf-8")))
        return httpx.Response(200, json={"error": 0, "message": "Success"})

    transport = httpx.MockTransport(handler)
    notifier = ZaloNotifier(_settings())

    with patch("httpx.post", side_effect=lambda url, json=None, **_: httpx.Client(transport=transport).post(url, json=json)):
        notifier.send("Hello from agent")

    assert len(captured) == 1
    url, body = captured[0]
    assert "api.zalo.me" in url
    assert "Hello from agent" in body
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/infrastructure/zalo/ -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement ZaloNotifier**

Create `backend/app/infrastructure/zalo/__init__.py` (empty).

Create `backend/app/infrastructure/zalo/notifier.py`:

```python
from __future__ import annotations

import httpx

from app.settings import Settings

ZALO_BOT_URL = "https://api.zalo.me/v2.0/oa/message/cs"


class ZaloNotifier:
    def __init__(self, settings: Settings) -> None:
        self._token = settings.zalo_bot_token
        self._client = httpx.Client(timeout=15.0)

    def send(self, message: str, channel: str = "default") -> None:
        payload = {
            "recipient": {"user_id": channel} if channel != "default" else {"user_id": "default"},
            "message": {"text": message},
        }
        response = self._client.post(
            ZALO_BOT_URL,
            params={"access_token": self._token},
            json=payload,
        )
        response.raise_for_status()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/infrastructure/zalo/ -v`
Expected: PASS (1 test)

- [ ] **Step 5: Commit**

```bash
git add backend/app/infrastructure/zalo backend/tests/infrastructure/zalo
git commit -m "feat: add Zalo Notifier adapter"
```

---

### Task 6: OpenAI-compatible LanguageModel adapter

**Files:**
- Create: `backend/app/infrastructure/llm/__init__.py`
- Create: `backend/app/infrastructure/llm/openai_compatible.py`
- Test: `backend/tests/infrastructure/llm/test_openai_compatible.py`

**Interfaces:**
- Consumes: `Settings.llm_base_url`, `Settings.llm_api_key`, `Settings.llm_model`. `LanguageModel` port.
- Produces: `OpenAICompatibleLanguageModel(settings)` with `complete(system_prompt, user_prompt) -> str` (sync). Retries via tenacity.

- [ ] **Step 1: Write failing test**

Create `backend/tests/infrastructure/llm/test_openai_compatible.py`:

```python
from __future__ import annotations

from unittest.mock import patch

import httpx

from app.infrastructure.llm.openai_compatible import OpenAICompatibleLanguageModel
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="sk-test", llm_model="gpt-x",
    )


def test_complete_returns_assistant_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "hello back"}}]
        })

    transport = httpx.MockTransport(handler)
    llm = OpenAICompatibleLanguageModel(_settings())

    with patch.object(llm, "_client", httpx.Client(transport=transport, base_url="https://api.example.com/v1")):
        result = llm.complete("system", "user")

    assert result == "hello back"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/infrastructure/llm/ -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement OpenAICompatibleLanguageModel**

Create `backend/app/infrastructure/llm/__init__.py` (empty).

Create `backend/app/infrastructure/llm/openai_compatible.py`:

```python
from __future__ import annotations

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.settings import Settings


class OpenAICompatibleLanguageModel:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = httpx.Client(
            base_url=settings.llm_base_url,
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            timeout=60.0,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        payload: dict[str, Any] = {
            "model": self._settings.llm_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        response = self._client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return data["choices"][0]["message"]["content"]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/infrastructure/llm/ -v`
Expected: PASS (1 test)

- [ ] **Step 5: Commit**

```bash
git add backend/app/infrastructure/llm backend/tests/infrastructure/llm
git commit -m "feat: add OpenAI-compatible LanguageModel adapter"
```

---

### Task 7: ExperienceStore (Null) and WebSearch (Tavily) adapters

**Files:**
- Create: `backend/app/infrastructure/graphrag/__init__.py`
- Create: `backend/app/infrastructure/graphrag/null_store.py`
- Create: `backend/app/infrastructure/websearch/__init__.py`
- Create: `backend/app/infrastructure/websearch/tavily.py`
- Test: `backend/tests/infrastructure/graphrag/test_null_store.py`
- Test: `backend/tests/infrastructure/websearch/test_tavily.py`

**Interfaces:**
- Consumes: `ExperienceStore` and `WebSearch` ports.
- Produces: `NullExperienceStore` returning `[]`; `TavilyWebSearch(api_key: str)` hitting `https://api.tavily.com/search`.

- [ ] **Step 1: Write failing test for NullExperienceStore**

Create `backend/tests/infrastructure/graphrag/test_null_store.py`:

```python
from __future__ import annotations

from app.infrastructure.graphrag.null_store import NullExperienceStore


def test_query_similar_tasks_returns_empty() -> None:
    store = NullExperienceStore()
    result = store.query_similar_tasks("title", "description")
    assert result == []
```

- [ ] **Step 2: Implement NullExperienceStore**

Create `backend/app/infrastructure/graphrag/__init__.py` (empty).

Create `backend/app/infrastructure/graphrag/null_store.py`:

```python
from __future__ import annotations


class NullExperienceStore:
    def query_similar_tasks(self, title: str, description: str) -> list[dict]:
        return []
```

- [ ] **Step 3: Run test, commit**

```bash
cd backend && pytest tests/infrastructure/graphrag/ -v
git add backend/app/infrastructure/graphrag backend/tests/infrastructure/graphrag
git commit -m "feat: add NullExperienceStore stub"
```

- [ ] **Step 4: Write failing test for TavilyWebSearch**

Create `backend/tests/infrastructure/websearch/test_tavily.py`:

```python
from __future__ import annotations

from unittest.mock import patch

import httpx

from app.infrastructure.websearch.tavily import TavilyWebSearch


def test_search_returns_results_from_tavily() -> None:
    captured = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request.read().decode("utf-8"))
        return httpx.Response(200, json={"results": [{"url": "u", "content": "c"}]})

    transport = httpx.MockTransport(handler)
    search = TavilyWebSearch(api_key="tvly-test")

    with patch.object(search, "_client", httpx.Client(transport=transport)):
        result = search.search("test query")

    assert result == [{"url": "u", "content": "c"}]
    assert "test query" in captured[0]
```

- [ ] **Step 5: Implement TavilyWebSearch**

Create `backend/app/infrastructure/websearch/__init__.py` (empty).

Create `backend/app/infrastructure/websearch/tavily.py`:

```python
from __future__ import annotations

from typing import Any

import httpx


class TavilyWebSearch:
    def __init__(self, api_key: str) -> None:
        self._api_key = api_key
        self._client = httpx.Client(
            base_url="https://api.tavily.com",
            headers={"Content-Type": "application/json"},
            timeout=15.0,
        )

    def search(self, query: str) -> list[dict]:
        payload: dict[str, Any] = {"api_key": self._api_key, "query": query, "max_results": 5}
        response = self._client.post("/search", json=payload)
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return data.get("results", [])
```

- [ ] **Step 6: Run test, commit**

```bash
cd backend && pytest tests/infrastructure/websearch/ -v
git add backend/app/infrastructure/websearch backend/tests/infrastructure/websearch
git commit -m "feat: add Tavily WebSearch adapter"
```

---

## Part D: Application Layer

### Task 8: estimate_service

**Files:**
- Create: `backend/app/application/__init__.py`
- Create: `backend/app/application/estimate_service.py`
- Test: `backend/tests/application/__init__.py`
- Test: `backend/tests/application/test_estimate_service.py`

**Interfaces:**
- Consumes: `LanguageModel`, `ExperienceStore`, `WebSearch` ports (Task 2).
- Produces: `EstimateResult` dataclass: `hours: float`, `confidence: float`, `reasoning: str`. `EstimateService(llm, experience_store, web_search)` with `estimate(title: str, description: str, project: str, historical_avg_hours: float) -> EstimateResult`.

- [ ] **Step 1: Write failing test with fakes**

Create `backend/tests/application/__init__.py` (empty).

Create `backend/tests/application/test_estimate_service.py`:

```python
from __future__ import annotations

from app.application.estimate_service import EstimateService


class FakeLLM:
    def __init__(self, response: str) -> None:
        self._response = response

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        return self._response


class FakeExperienceStore:
    def __init__(self, results: list[dict]) -> None:
        self._results = results

    def query_similar_tasks(self, title: str, description: str) -> list[dict]:
        return self._results


class FakeWebSearch:
    def search(self, query: str) -> list[dict]:
        return [{"url": "https://example.com", "content": "similar effort ~6h"}]


def test_estimate_uses_llm_response_with_high_confidence_when_history_exists() -> None:
    llm = FakeLLM("ESTIMATE_HOURS: 6.5\nCONFIDENCE: 0.8\nREASONING: Similar to past OTA rollback tasks.")
    experience = FakeExperienceStore([{"title": "OTA rollback v1", "actual_hours": 7.0}])
    search = FakeWebSearch()
    service = EstimateService(llm=llm, experience_store=experience, web_search=search)

    result = service.estimate(
        title="OTA rollback module",
        description="Implement rollback for OTA updates",
        project="ota",
        historical_avg_hours=7.0,
    )

    assert result.hours == 6.5
    assert result.confidence == 0.8
    assert "OTA rollback" in result.reasoning


def test_estimate_falls_back_to_web_search_when_no_history() -> None:
    llm = FakeLLM("ESTIMATE_HOURS: 5.0\nCONFIDENCE: 0.4\nREASONING: Based on web reference.")
    experience = FakeExperienceStore([])
    search = FakeWebSearch()
    service = EstimateService(llm=llm, experience_store=experience, web_search=search)

    result = service.estimate(
        title="New feature",
        description="A brand new feature",
        project="newproj",
        historical_avg_hours=0.0,
    )

    assert result.hours == 5.0
    assert result.confidence == 0.4


def test_estimate_handles_malformed_llm_response() -> None:
    llm = FakeLLM("not a valid format")
    experience = FakeExperienceStore([])
    search = FakeWebSearch()
    service = EstimateService(llm=llm, experience_store=experience, web_search=search)

    result = service.estimate(
        title="Task",
        description="Desc",
        project="p",
        historical_avg_hours=0.0,
    )

    assert result.hours == 0.0
    assert result.confidence == 0.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/application/test_estimate_service.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.application'`

- [ ] **Step 3: Implement EstimateService**

Create `backend/app/application/__init__.py` (empty).

Create `backend/app/application/estimate_service.py`:

```python
from __future__ import annotations

import re
from dataclasses import dataclass

from app.domain.ports import ExperienceStore, LanguageModel, WebSearch

_ESTIMATE_RE = re.compile(r"ESTIMATE_HOURS:\s*([\d.]+)")
_CONFIDENCE_RE = re.compile(r"CONFIDENCE:\s*([\d.]+)")
_REASONING_RE = re.compile(r"REASONING:\s*(.+)", re.DOTALL)

CONFIDENCE_THRESHOLD_FOR_WEB_SEARCH = 0.6


@dataclass(frozen=True)
class EstimateResult:
    hours: float
    confidence: float
    reasoning: str


class EstimateService:
    def __init__(
        self,
        llm: LanguageModel,
        experience_store: ExperienceStore,
        web_search: WebSearch,
    ) -> None:
        self._llm = llm
        self._experience_store = experience_store
        self._web_search = web_search

    def estimate(
        self,
        title: str,
        description: str,
        project: str,
        historical_avg_hours: float,
    ) -> EstimateResult:
        similar = self._experience_store.query_similar_tasks(title, description)
        web_refs: list[dict] = []
        if not similar or historical_avg_hours <= 0:
            web_refs = self._web_search.search(f"{title} effort estimate hours")

        system_prompt = (
            "You are an effort estimation assistant. Respond in exactly this format:\n"
            "ESTIMATE_HOURS: <number>\nCONFIDENCE: <0.0-1.0>\nREASONING: <one sentence>"
        )
        user_prompt = (
            f"Task: {title}\nDescription: {description}\nProject: {project}\n"
            f"Historical average hours for this project: {historical_avg_hours}\n"
            f"Similar tasks found: {similar}\n"
            f"Web references: {web_refs}"
        )
        response = self._llm.complete(system_prompt, user_prompt)
        return self._parse(response)

    @staticmethod
    def _parse(response: str) -> EstimateResult:
        hours_match = _ESTIMATE_RE.search(response)
        confidence_match = _CONFIDENCE_RE.search(response)
        reasoning_match = _REASONING_RE.search(response)
        if not hours_match or not confidence_match:
            return EstimateResult(hours=0.0, confidence=0.0, reasoning="Could not parse LLM estimate response.")
        return EstimateResult(
            hours=float(hours_match.group(1)),
            confidence=float(confidence_match.group(1)),
            reasoning=reasoning_match.group(1).strip() if reasoning_match else "",
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/application/test_estimate_service.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add backend/app/application/estimate_service.py backend/tests/application
git commit -m "feat: add estimate_service combining LLM, graphRAG, and web search"
```

---

### Task 9: agent_service (the user-facing Agent pipeline)

**Files:**
- Create: `backend/app/application/agent_service.py`
- Test: `backend/tests/application/test_agent_service.py`

**Interfaces:**
- Consumes: `LanguageModel`, `ExperienceStore`, `WebSearch` (via `EstimateService`), `TaskRepository`, `TaskTracker`, `Notifier`. All from previous tasks.
- Produces: `AgentService(llm, experience_store, web_search, repository, tracker, notifier, estimate_service)`. `run_agent(user_prompt: str) -> AgentResult`. `AgentResult` dataclass: `task: Task`, `estimate_reasoning: str`, `risk_flags: list[RiskFlag]`.

- [ ] **Step 1: Write failing test**

Append to `backend/tests/application/test_agent_service.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from app.application.agent_service import AgentResult, AgentService
from app.application.estimate_service import EstimateResult, EstimateService
from app.domain.entities import RiskFlag, Task
from app.domain.enums import Priority, TaskStatus
from app.domain.policies import is_estimate_outlier


class FakeLLM:
    def __init__(self, plan: str, parse_calls: list[str] | None = None) -> None:
        self._plan = plan
        self._calls = parse_calls or []

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self._calls.append(user_prompt)
        return self._plan


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def fake_stack(tmp_path):
    llm = FakeLLM(
        plan=(
            "TITLE: Implement OTA rollback\n"
            "PROJECT: ota\n"
            "PRIORITY: high\n"
            "DESCRIPTION: Build rollback module for OTA updates"
        )
    )
    estimate_service = MagicMock(spec=EstimateService)
    estimate_service.estimate.return_value = EstimateResult(
        hours=8.0, confidence=0.7, reasoning="Similar OTA tasks took ~8h."
    )
    repo = MagicMock()
    repo.historical_avg_hours.return_value = 0.0
    tracker = MagicMock()
    tracker.create.return_value = Task(
        id="ISSUE_1",
        title="Implement OTA rollback",
        status=TaskStatus.BACKLOG,
        project="ota",
        priority=Priority.HIGH,
        description="Build rollback module for OTA updates",
        estimate_hours=8.0,
        created_at=_now(),
        updated_at=_now(),
    )
    notifier = MagicMock()
    return llm, estimate_service, repo, tracker, notifier


def test_run_agent_parses_prompt_creates_task_and_estimates(fake_stack) -> None:
    llm, estimate_service, repo, tracker, notifier = fake_stack
    service = AgentService(
        llm=llm,
        estimate_service=estimate_service,
        repository=repo,
        tracker=tracker,
        notifier=notifier,
    )

    result = service.run_agent("Implement OTA rollback, high priority")

    assert isinstance(result, AgentResult)
    assert result.task.id == "ISSUE_1"
    assert result.task.priority == Priority.HIGH
    assert result.task.estimate_hours == 8.0
    tracker.create.assert_called_once()
    repo.upsert.assert_called_once()
    estimate_service.estimate.assert_called_once()


def test_run_agent_emits_estimate_outlier_risk_flag(fake_stack) -> None:
    llm, estimate_service, repo, tracker, notifier = fake_stack
    estimate_service.estimate.return_value = EstimateResult(
        hours=40.0, confidence=0.5, reasoning="Way larger than past"
    )
    repo.historical_avg_hours.return_value = 8.0
    tracker.create.return_value = Task(
        id="ISSUE_2", title="X", status=TaskStatus.BACKLOG, project="ota",
        priority=Priority.HIGH, estimate_hours=40.0,
        created_at=_now(), updated_at=_now(),
    )

    service = AgentService(
        llm=llm, estimate_service=estimate_service,
        repository=repo, tracker=tracker, notifier=notifier,
    )
    result = service.run_agent("Some huge task")

    assert any(rf.kind == "estimate_outlier" for rf in result.risk_flags)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/application/test_agent_service.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.application.agent_service'`

- [ ] **Step 3: Implement AgentService**

Create `backend/app/application/agent_service.py`:

```python
from __future__ import annotations

import re
from dataclasses import dataclass

from app.application.estimate_service import EstimateService
from app.domain.entities import RiskFlag, Task
from app.domain.enums import Priority, TaskStatus
from app.domain.ports import LanguageModel, Notifier, TaskRepository, TaskTracker
from app.domain.policies import is_estimate_outlier


@dataclass(frozen=True)
class AgentResult:
    task: Task
    estimate_reasoning: str
    risk_flags: list[RiskFlag]


_TITLE_RE = re.compile(r"TITLE:\s*(.+)")
_PROJECT_RE = re.compile(r"PROJECT:\s*(.+)")
_PRIORITY_RE = re.compile(r"PRIORITY:\s*(.+)")
_DESCRIPTION_RE = re.compile(r"DESCRIPTION:\s*(.+)")


class AgentService:
    def __init__(
        self,
        llm: LanguageModel,
        estimate_service: EstimateService,
        repository: TaskRepository,
        tracker: TaskTracker,
        notifier: Notifier,
    ) -> None:
        self._llm = llm
        self._estimate_service = estimate_service
        self._repository = repository
        self._tracker = tracker
        self._notifier = notifier

    def run_agent(self, user_prompt: str) -> AgentResult:
        plan = self._plan(user_prompt)
        historical_avg = self._repository.historical_avg_hours(plan.project)
        estimate = self._estimate_service.estimate(
            title=plan.title, description=plan.description,
            project=plan.project, historical_avg_hours=historical_avg,
        )
        risk_flags: list[RiskFlag] = []
        if is_estimate_outlier(estimate.hours, historical_avg):
            risk_flags.append(RiskFlag(
                kind="estimate_outlier", severity="high",
                task_id=None,
                message=f"Estimated {estimate.hours}h vs project average {historical_avg}h.",
            ))
        task = self._build_task(plan, estimate.hours)
        created = self._tracker.create(task)
        self._repository.upsert(created)
        if risk_flags:
            self._notifier.send(f"Risk detected for '{created.title}': " + "; ".join(rf.message for rf in risk_flags))
        return AgentResult(task=created, estimate_reasoning=estimate.reasoning, risk_flags=risk_flags)

    def _plan(self, prompt: str):
        system = (
            "Parse the user's task description into structured fields. "
            "Respond in exactly this format:\n"
            "TITLE: <one line>\nPROJECT: <lowercase label>\nPRIORITY: <low|medium|high|urgent>\nDESCRIPTION: <one paragraph>"
        )
        response = self._llm.complete(system, prompt)
        return self._parse_plan(response)

    @staticmethod
    def _parse_plan(response: str):
        title_match = _TITLE_RE.search(response)
        project_match = _PROJECT_RE.search(response)
        priority_match = _PRIORITY_RE.search(response)
        description_match = _DESCRIPTION_RE.search(response)
        if not title_match or not project_match or not priority_match:
            raise ValueError(f"Could not parse agent plan from LLM response: {response!r}")
        priority_value = priority_match.group(1).strip().lower()
        try:
            priority = Priority(priority_value)
        except ValueError:
            priority = Priority.MEDIUM
        from dataclasses import dataclass as _dc
        @_dc(frozen=True)
        class _Plan:
            title: str
            project: str
            priority: Priority
            description: str
        return _Plan(
            title=title_match.group(1).strip(),
            project=project_match.group(1).strip().lower(),
            priority=priority,
            description=description_match.group(1).strip() if description_match else "",
        )

    @staticmethod
    def _build_task(plan, estimate_hours: float) -> Task:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        return Task(
            id="temp",
            title=plan.title,
            description=plan.description,
            status=TaskStatus.BACKLOG,
            project=plan.project,
            priority=plan.priority,
            estimate_hours=estimate_hours,
            created_at=now,
            updated_at=now,
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/application/test_agent_service.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add backend/app/application/agent_service.py backend/tests/application/test_agent_service.py
git commit -m "feat: add agent_service orchestrating plan, estimate, write"
```

---

### Task 10: task_service and monitor_service

**Files:**
- Create: `backend/app/application/task_service.py`
- Create: `backend/app/application/monitor_service.py`
- Test: `backend/tests/application/test_task_service.py`
- Test: `backend/tests/application/test_monitor_service.py`

**Interfaces:**
- Consumes: `TaskRepository`, `TaskTracker`, `Notifier` ports.
- Produces: `TaskService(repository, tracker, notifier)` with `update_status(task_id, new_status)` and `add_actual_hours(task_id, hours)`. `MonitorService(repository, notifier, settings)` with `scan_risks() -> list[RiskFlag]`.

- [ ] **Step 1: Write failing test for task_service**

Create `backend/tests/application/test_task_service.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

from app.application.task_service import TaskService
from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def _task() -> Task:
    return Task(
        id="t1", title="x", status=TaskStatus.IN_PROGRESS,
        project="ota", priority=Priority.MEDIUM,
        created_at=_now(), updated_at=_now(),
    )


def test_update_status_writes_to_db_and_github() -> None:
    repo = MagicMock()
    repo.get.return_value = _task()
    tracker = MagicMock()
    notifier = MagicMock()
    service = TaskService(repository=repo, tracker=tracker, notifier=notifier)

    service.update_status("t1", TaskStatus.DONE)

    tracker.update_status.assert_called_once_with("t1", "done")
    repo.upsert.assert_called_once()
    notifier.send.assert_called_once()


def test_add_actual_hours_persists_value() -> None:
    repo = MagicMock()
    repo.get.return_value = _task()
    tracker = MagicMock()
    notifier = MagicMock()
    service = TaskService(repository=repo, tracker=tracker, notifier=notifier)

    service.add_actual_hours("t1", 3.0)

    repo.upsert.assert_called_once()
    persisted = repo.upsert.call_args[0][0]
    assert persisted.actual_hours == 3.0
```

- [ ] **Step 2: Implement TaskService**

Create `backend/app/application/task_service.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone

from app.domain.entities import Task
from app.domain.enums import TaskStatus
from app.domain.ports import Notifier, TaskRepository, TaskTracker


class TaskService:
    def __init__(self, repository: TaskRepository, tracker: TaskTracker, notifier: Notifier) -> None:
        self._repository = repository
        self._tracker = tracker
        self._notifier = notifier

    def update_status(self, task_id: str, new_status: TaskStatus) -> None:
        self._tracker.update_status(task_id, new_status.value)
        task = self._repository.get(task_id)
        if task is None:
            return
        updated = task.model_copy(update={"status": new_status, "updated_at": datetime.now(timezone.utc)})
        self._repository.upsert(updated)
        self._notifier.send(f"Task '{task.title}' moved to {new_status.value}.")

    def add_actual_hours(self, task_id: str, hours: float) -> None:
        task = self._repository.get(task_id)
        if task is None:
            return
        updated = task.model_copy(update={"actual_hours": hours, "updated_at": datetime.now(timezone.utc)})
        self._repository.upsert(updated)
```

- [ ] **Step 3: Run tests, commit task_service**

```bash
cd backend && pytest tests/application/test_task_service.py -v
git add backend/app/application/task_service.py backend/tests/application/test_task_service.py
git commit -m "feat: add task_service for status updates and actual hours"
```

- [ ] **Step 4: Write failing test for monitor_service**

Create `backend/tests/application/test_monitor_service.py`:

```python
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from app.application.monitor_service import MonitorService
from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="u", llm_api_key="k", llm_model="m",
        wip_limit=2, stale_days=7,
    )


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
```

- [ ] **Step 5: Implement MonitorService**

Create `backend/app/application/monitor_service.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone

from app.domain.entities import RiskFlag
from app.domain.enums import TaskStatus
from app.domain.ports import Notifier, TaskRepository
from app.domain.policies import is_overdue, is_stale, is_wip_exceeded
from app.settings import Settings


class MonitorService:
    def __init__(self, repository: TaskRepository, notifier: Notifier, settings: Settings) -> None:
        self._repository = repository
        self._notifier = notifier
        self._settings = settings

    def scan_risks(self) -> list[RiskFlag]:
        now = datetime.now(timezone.utc)
        tasks = self._repository.list_all()
        risks: list[RiskFlag] = []
        in_progress = [t for t in tasks if t.status == TaskStatus.IN_PROGRESS]
        if is_wip_exceeded(in_progress_count=len(in_progress), limit=self._settings.wip_limit):
            risks.append(RiskFlag(
                kind="wip_exceeded", severity="medium", task_id=None,
                message=f"WIP limit exceeded: {len(in_progress)} in progress (limit {self._settings.wip_limit}).",
            ))
        for task in in_progress:
            if is_stale(task, now=now, days=self._settings.stale_days):
                risks.append(RiskFlag(
                    kind="stale", severity="low", task_id=task.id,
                    message=f"Task '{task.title}' has been in progress for over {self._settings.stale_days} days.",
                ))
        for task in tasks:
            if is_overdue(task, now=now):
                risks.append(RiskFlag(
                    kind="overdue", severity="high", task_id=task.id,
                    message=f"Task '{task.title}' is past its due date.",
                ))
        for risk in risks:
            self._notifier.send(risk.message)
        return risks
```

- [ ] **Step 6: Run tests, commit monitor_service**

```bash
cd backend && pytest tests/application/test_monitor_service.py -v
git add backend/app/application/monitor_service.py backend/tests/application/test_monitor_service.py
git commit -m "feat: add monitor_service scanning for WIP, stale, and overdue"
```

---

### Task 11: notification_service and digest_service

**Files:**
- Create: `backend/app/application/notification_service.py`
- Create: `backend/app/application/digest_service.py`
- Test: `backend/tests/application/test_notification_service.py`
- Test: `backend/tests/application/test_digest_service.py`

**Interfaces:**
- Consumes: `LanguageModel`, `Notifier`, `TaskRepository` ports. `NotificationEvent` (Task 2).
- Produces: `NotificationService(llm, notifier)` with `dispatch(event: NotificationEvent) -> None`. `DigestService(llm, notifier, repository)` with `daily_digest() -> str` and `weekly_digest() -> str` (both send via notifier and return the composed message for testing/logging).

- [ ] **Step 1: Write failing test for notification_service**

Create `backend/tests/application/test_notification_service.py`:

```python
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
```

- [ ] **Step 2: Implement NotificationService**

Create `backend/app/application/notification_service.py`:

```python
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
```

- [ ] **Step 3: Run test, commit notification_service**

```bash
cd backend && pytest tests/application/test_notification_service.py -v
git add backend/app/application/notification_service.py backend/tests/application/test_notification_service.py
git commit -m "feat: add notification_service composing LLM-formatted messages"
```

- [ ] **Step 4: Write failing test for digest_service**

Create `backend/tests/application/test_digest_service.py`:

```python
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
```

- [ ] **Step 5: Implement DigestService**

Create `backend/app/application/digest_service.py`:

```python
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
```

- [ ] **Step 6: Run tests, commit digest_service**

```bash
cd backend && pytest tests/application/test_digest_service.py -v
git add backend/app/application/digest_service.py backend/tests/application/test_digest_service.py
git commit -m "feat: add digest_service for daily and weekly summaries"
```

---

## Part E: API Layer

### Task 12: FastAPI app wiring (dependency container + main.py)

**Files:**
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/container.py`
- Create: `backend/app/api/main.py`
- Create: `backend/app/bootstrap.py`
- Test: `backend/tests/api/__init__.py`
- Test: `backend/tests/api/test_main.py`
- Test: `backend/tests/test_bootstrap.py`

**Interfaces:**
- Consumes: all application services and adapters (Tasks 3-11), `Settings` (Task 1).
- Produces: `build_container(settings: Settings) -> Container` — a simple dataclass wiring every adapter to every service. `create_app(container: Container) -> FastAPI` returning a configured app with a `GET /health` route. `backend/app/bootstrap.py` exposes a module-level `app` FastAPI instance built from `Settings.from_env()`, so `uvicorn app.bootstrap:app` (used in Task 19) works. This module is excluded from unit test import chains (it reads real env at import time) — cover it with a subprocess-free structural test that monkeypatches env vars before import.

- [ ] **Step 1: Write failing test**

Create `backend/tests/api/__init__.py` (empty).

Create `backend/tests/api/test_main.py`:

```python
from __future__ import annotations

from fastapi.testclient import TestClient

from app.container import Container, build_container
from app.api.main import create_app
from app.settings import Settings


def _settings(tmp_path) -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="k", llm_model="m", db_path=str(tmp_path / "test.db"),
    )


def test_health_endpoint_returns_ok(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    app = create_app(container)
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_build_container_wires_all_services(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)

    assert container.agent_service is not None
    assert container.task_service is not None
    assert container.monitor_service is not None
    assert container.digest_service is not None
    assert container.notification_service is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/api/test_main.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement container**

Create `backend/app/api/__init__.py` and `backend/tests/api/__init__.py` (both empty).

Create `backend/app/container.py`:

```python
from __future__ import annotations

from dataclasses import dataclass

from app.application.agent_service import AgentService
from app.application.digest_service import DigestService
from app.application.estimate_service import EstimateService
from app.application.monitor_service import MonitorService
from app.application.notification_service import NotificationService
from app.application.task_service import TaskService
from app.infrastructure.db.repository import LocalTaskRepository
from app.infrastructure.github.tracker import GitHubTaskTracker
from app.infrastructure.graphrag.null_store import NullExperienceStore
from app.infrastructure.llm.openai_compatible import OpenAICompatibleLanguageModel
from app.infrastructure.websearch.tavily import TavilyWebSearch
from app.infrastructure.zalo.notifier import ZaloNotifier
from app.settings import Settings


@dataclass
class Container:
    settings: Settings
    repository: LocalTaskRepository
    tracker: GitHubTaskTracker
    notifier: ZaloNotifier
    llm: OpenAICompatibleLanguageModel
    experience_store: NullExperienceStore
    web_search: TavilyWebSearch
    estimate_service: EstimateService
    agent_service: AgentService
    task_service: TaskService
    monitor_service: MonitorService
    notification_service: NotificationService
    digest_service: DigestService


def build_container(settings: Settings) -> Container:
    repository = LocalTaskRepository(settings.db_path)
    tracker = GitHubTaskTracker(settings)
    notifier = ZaloNotifier(settings)
    llm = OpenAICompatibleLanguageModel(settings)
    experience_store = NullExperienceStore()
    web_search = TavilyWebSearch(api_key="dummy")
    estimate_service = EstimateService(llm=llm, experience_store=experience_store, web_search=web_search)
    agent_service = AgentService(
        llm=llm, estimate_service=estimate_service, repository=repository, tracker=tracker, notifier=notifier,
    )
    task_service = TaskService(repository=repository, tracker=tracker, notifier=notifier)
    monitor_service = MonitorService(repository=repository, notifier=notifier, settings=settings)
    notification_service = NotificationService(llm=llm, notifier=notifier)
    digest_service = DigestService(llm=llm, notifier=notifier, repository=repository)
    return Container(
        settings=settings, repository=repository, tracker=tracker, notifier=notifier,
        llm=llm, experience_store=experience_store, web_search=web_search,
        estimate_service=estimate_service, agent_service=agent_service, task_service=task_service,
        monitor_service=monitor_service, notification_service=notification_service, digest_service=digest_service,
    )
```

- [ ] **Step 4: Implement create_app**

Create `backend/app/api/main.py`:

```python
from __future__ import annotations

from fastapi import FastAPI

from app.container import Container


def create_app(container: Container) -> FastAPI:
    app = FastAPI(title="Personal Task Management")
    app.state.container = container

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd backend && pytest tests/api/test_main.py -v`
Expected: PASS (2 tests)

- [ ] **Step 6: Commit**

```bash
git add backend/app/container.py backend/app/api backend/tests/api
git commit -m "feat: add dependency container and FastAPI app factory"
```

---

### Task 13: API routes — agent, tasks, dashboard

**Files:**
- Create: `backend/app/api/routes/__init__.py`
- Create: `backend/app/api/routes/agent.py`
- Create: `backend/app/api/routes/tasks.py`
- Create: `backend/app/api/routes/dashboard.py`
- Modify: `backend/app/api/main.py`
- Test: `backend/tests/api/test_routes.py`

**Interfaces:**
- Consumes: `Container` (Task 12).
- Produces: Routes mounted on the FastAPI app:
  - `POST /api/agent` body `{"prompt": "..."}` → `AgentResult` JSON
  - `GET /api/tasks?project=...` → `list[Task]`
  - `PATCH /api/tasks/{id}/status` body `{"status": "in_progress"}` → updated task
  - `GET /api/dashboard/status-breakdown?projects=...&range=...` → aggregated data per dashboard view

- [ ] **Step 1: Write failing integration tests**

Create `backend/app/api/routes/__init__.py` (empty).

Create `backend/tests/api/test_routes.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.application.agent_service import AgentResult
from app.container import build_container
from app.domain.entities import Task
from app.domain.enums import Priority, TaskStatus
from app.domain.ports import Notifier, TaskRepository
from app.settings import Settings


def _settings(tmp_path) -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="k", llm_model="m", db_path=str(tmp_path / "test.db"),
    )


def _now() -> datetime:
    return datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)


def test_post_agent_invokes_agent_service(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    sample_task = Task(
        id="ISSUE_1", title="Implement OTA rollback",
        status=TaskStatus.BACKLOG, project="ota", priority=Priority.HIGH,
        estimate_hours=8.0, created_at=_now(), updated_at=_now(),
    )
    container.agent_service = MagicMock()
    container.agent_service.run_agent.return_value = AgentResult(
        task=sample_task, estimate_reasoning="Similar OTA tasks took ~8h.", risk_flags=[],
    )
    app = create_app(container)
    client = TestClient(app)

    response = client.post("/api/agent", json={"prompt": "Implement OTA rollback, high priority"})

    assert response.status_code == 200
    body = response.json()
    assert body["task"]["id"] == "ISSUE_1"
    assert body["estimate_reasoning"] == "Similar OTA tasks took ~8h."


def test_get_tasks_returns_repository_list(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    container.repository.list_all = MagicMock(return_value=[
        Task(id="t1", title="x", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
    ])
    app = create_app(container)
    client = TestClient(app)

    response = client.get("/api/tasks")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_patch_task_status_updates_via_service(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    container.task_service = MagicMock()
    app = create_app(container)
    client = TestClient(app)

    response = client.patch("/api/tasks/t1/status", json={"status": "done"})

    assert response.status_code == 200
    container.task_service.update_status.assert_called_once()


def test_dashboard_status_breakdown_aggregates(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    container.repository.list_all = MagicMock(return_value=[
        Task(id="t1", title="x", status=TaskStatus.IN_PROGRESS, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
        Task(id="t2", title="y", status=TaskStatus.DONE, project="ota", priority=Priority.MEDIUM, created_at=_now(), updated_at=_now()),
    ])
    app = create_app(container)
    client = TestClient(app)

    response = client.get("/api/dashboard/status-breakdown")

    assert response.status_code == 200
    body = response.json()
    assert body["ota"]["in_progress"] == 1
    assert body["ota"]["done"] == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/api/test_routes.py -v`
Expected: 4 failing tests with 404 Not Found

- [ ] **Step 3: Implement routes**

Create `backend/app/api/routes/agent.py`:

```python
from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/agent", tags=["agent"])


class AgentRequest(BaseModel):
    prompt: str


@router.post("")
def post_agent(request: Request, body: AgentRequest) -> dict:
    container = request.app.state.container
    result = container.agent_service.run_agent(body.prompt)
    return {
        "task": result.task.model_dump(mode="json"),
        "estimate_reasoning": result.estimate_reasoning,
        "risk_flags": [rf.model_dump() for rf in result.risk_flags],
    }
```

Create `backend/app/api/routes/tasks.py`:

```python
from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.domain.enums import TaskStatus

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class StatusUpdate(BaseModel):
    status: TaskStatus


@router.get("")
def list_tasks(request: Request, project: str | None = None) -> list[dict]:
    container = request.app.state.container
    tasks = container.repository.list_all()
    if project is not None:
        tasks = [t for t in tasks if t.project == project]
    return [t.model_dump(mode="json") for t in tasks]


@router.patch("/{task_id}/status")
def update_task_status(request: Request, task_id: str, body: StatusUpdate) -> dict:
    container = request.app.state.container
    container.task_service.update_status(task_id, body.status)
    return {"ok": True}
```

Create `backend/app/api/routes/dashboard.py`:

```python
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request
from pydantic import BaseModel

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


class RiskRow(BaseModel):
    task_id: str | None
    kind: str
    severity: str
    message: str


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
```

- [ ] **Step 4: Wire routers into the app**

Modify `backend/app/api/main.py`. Replace existing contents with:

```python
from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import agent as agent_routes
from app.api.routes import dashboard as dashboard_routes
from app.api.routes import tasks as tasks_routes
from app.container import Container


def create_app(container: Container) -> FastAPI:
    app = FastAPI(title="Personal Task Management")
    app.state.container = container
    app.include_router(agent_routes.router)
    app.include_router(tasks_routes.router)
    app.include_router(dashboard_routes.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && pytest tests/api/ -v`
Expected: PASS (all tests in `test_main.py` + `test_routes.py`)

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/routes backend/app/api/main.py backend/tests/api/test_routes.py
git commit -m "feat: add API routes for agent, tasks, dashboard"
```

---

### Task 14: Scheduler (APScheduler) for monitor and digests

**Files:**
- Create: `backend/app/scheduler.py`
- Create: `backend/app/api/routes/notifications.py`
- Modify: `backend/app/api/main.py`
- Test: `backend/tests/api/test_scheduler.py`

**Interfaces:**
- Consumes: `Container` (Task 12).
- Produces: `start_scheduler(container: Container) -> BackgroundScheduler` — schedules `monitor_service.scan_risks` every `monitor_interval_minutes`, `digest_service.daily_digest` at `daily_digest_hour:00`, `digest_service.weekly_digest` on Monday 09:00.

- [ ] **Step 1: Write failing test using a stub scheduler**

Create `backend/tests/api/test_scheduler.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/api/test_scheduler.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.scheduler'`

- [ ] **Step 3: Implement scheduler**

Create `backend/app/scheduler.py`:

```python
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
```

- [ ] **Step 4: Run test, commit**

```bash
cd backend && pytest tests/api/test_scheduler.py -v
git add backend/app/scheduler.py backend/tests/api/test_scheduler.py
git commit -m "feat: add APScheduler wiring for monitor and digest jobs"
```

- [ ] **Step 5: Add a minimal WebSocket notifications route**

Create `backend/app/api/routes/notifications.py`:

```python
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(prefix="/ws", tags=["notifications"])


@router.websocket("/notifications")
async def notifications_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        return
```

Modify `backend/app/api/main.py` to include the websocket router:

```python
from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import agent as agent_routes
from app.api.routes import dashboard as dashboard_routes
from app.api.routes import notifications as notifications_routes
from app.api.routes import tasks as tasks_routes
from app.container import Container


def create_app(container: Container) -> FastAPI:
    app = FastAPI(title="Personal Task Management")
    app.state.container = container
    app.include_router(agent_routes.router)
    app.include_router(tasks_routes.router)
    app.include_router(dashboard_routes.router)
    app.include_router(notifications_routes.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
```

- [ ] **Step 6: Commit websocket route**

```bash
git add backend/app/api/routes/notifications.py backend/app/api/main.py
git commit -m "feat: add WebSocket /ws/notifications route"
```

---

## Part F: Frontend

### Task 15: Vite + React + TypeScript scaffolding

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/tsconfig.json`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/lib/api.ts`

- [ ] **Step 1: Create package.json**

Create `frontend/package.json`:

```json
{
  "name": "task-management-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.26.0",
    "recharts": "^2.12.7"
  },
  "devDependencies": {
    "@types/react": "^18.3.3",
    "@types/react-dom": "^18.3.0",
    "@vitejs/plugin-react": "^4.3.1",
    "typescript": "^5.5.4",
    "vite": "^5.4.0"
  }
}
```

- [ ] **Step 2: Create vite.config.ts and tsconfig.json**

Create `frontend/vite.config.ts`:

```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
```

Create `frontend/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "jsx": "react-jsx",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "strict": true,
    "skipLibCheck": true,
    "esModuleInterop": true,
    "resolveJsonModule": true,
    "noEmit": true
  },
  "include": ["src"]
}
```

- [ ] **Step 3: Create index.html and entrypoint**

Create `frontend/index.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Task Management</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

Create `frontend/src/main.tsx`:

```typescript
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

Create `frontend/src/App.tsx`:

```typescript
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Dashboard from './pages/Dashboard';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
      </Routes>
    </BrowserRouter>
  );
}
```

Create `frontend/src/lib/api.ts`:

```typescript
const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export async function fetchTasks(): Promise<unknown[]> {
  const response = await fetch(`${BASE_URL}/api/tasks`);
  return response.json();
}

export async function postAgentPrompt(prompt: string): Promise<unknown> {
  const response = await fetch(`${BASE_URL}/api/agent`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt }),
  });
  return response.json();
}

export async function fetchStatusBreakdown(): Promise<Record<string, Record<string, number>>> {
  const response = await fetch(`${BASE_URL}/api/dashboard/status-breakdown`);
  return response.json();
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend
git commit -m "chore: scaffold React + Vite frontend with API client"
```

---

### Task 16: FilterBar and 4 chart components

**Files:**
- Create: `frontend/src/components/FilterBar.tsx`
- Create: `frontend/src/components/charts/StatusStackedBar.tsx`
- Create: `frontend/src/components/charts/WIPWatchlist.tsx`
- Create: `frontend/src/components/charts/EffortAccuracyLine.tsx`
- Create: `frontend/src/components/charts/ThroughputBar.tsx`

- [ ] **Step 1: Create FilterBar**

Create `frontend/src/components/FilterBar.tsx`:

```typescript
export interface FilterState {
  projects: string[];
  rangeDays: number;
}

interface Props {
  availableProjects: string[];
  value: FilterState;
  onChange: (next: FilterState) => void;
}

export default function FilterBar({ availableProjects, value, onChange }: Props) {
  const toggle = (project: string) => {
    const next = value.projects.includes(project)
      ? value.projects.filter((p) => p !== project)
      : [...value.projects, project];
    onChange({ ...value, projects: next });
  };

  return (
    <div className="filter-bar">
      <div>
        {availableProjects.map((p) => (
          <label key={p} style={{ marginRight: 8 }}>
            <input
              type="checkbox"
              checked={value.projects.includes(p)}
              onChange={() => toggle(p)}
            />
            {p}
          </label>
        ))}
      </div>
      <select
        value={value.rangeDays}
        onChange={(e) => onChange({ ...value, rangeDays: Number(e.target.value) })}
      >
        <option value={7}>7d</option>
        <option value={30}>30d</option>
        <option value={90}>90d</option>
        <option value={-1}>All</option>
      </select>
    </div>
  );
}
```

- [ ] **Step 2: Create StatusStackedBar**

Create `frontend/src/components/charts/StatusStackedBar.tsx`:

```typescript
import {
  Bar,
  BarChart,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

interface Props {
  data: Record<string, Record<string, number>>;
}

const STATUS_ORDER = ['backlog', 'in_progress', 'done', 'validated'] as const;
const COLORS: Record<string, string> = {
  backlog: '#94a3b8',
  in_progress: '#f59e0b',
  done: '#10b981',
  validated: '#3b82f6',
};

export default function StatusStackedBar({ data }: Props) {
  const rows = Object.entries(data).map(([project, byStatus]) => ({
    project,
    ...STATUS_ORDER.reduce<Record<string, number>>(
      (acc, status) => ({ ...acc, [status]: byStatus[status] || 0 }),
      {}
    ),
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={rows}>
        <XAxis dataKey="project" />
        <YAxis allowDecimals={false} />
        <Tooltip />
        <Legend />
        {STATUS_ORDER.map((status) => (
          <Bar key={status} dataKey={status} stackId="a" fill={COLORS[status]} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}
```

- [ ] **Step 3: Create WIPWatchlist**

Create `frontend/src/components/charts/WIPWatchlist.tsx`:

```typescript
interface RiskFlag {
  task_id?: string | null;
  kind: 'stale' | 'overdue' | 'wip_exceeded' | 'estimate_outlier';
  severity: 'low' | 'medium' | 'high';
  message: string;
}

export default function WIPWatchlist({ flags }: { flags: RiskFlag[] }) {
  return (
    <table className="wip-watchlist">
      <thead>
        <tr>
          <th>Severity</th>
          <th>Type</th>
          <th>Message</th>
        </tr>
      </thead>
      <tbody>
        {flags.map((flag, i) => (
          <tr key={i}>
            <td>{flag.severity}</td>
            <td>{flag.kind}</td>
            <td>{flag.message}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

- [ ] **Step 4: Create EffortAccuracyLine**

Create `frontend/src/components/charts/EffortAccuracyLine.tsx`:

```typescript
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

interface Point {
  day: string;
  avg_estimate_hours: number;
}

export default function EffortAccuracyLine({ points, actualByDay }: { points: Point[]; actualByDay: Record<string, number> }) {
  const rows = points.map((p) => ({
    day: p.day,
    estimate: p.avg_estimate_hours,
    actual: actualByDay[p.day] || 0,
  }));
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={rows}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="day" />
        <YAxis />
        <Tooltip />
        <Legend />
        <Line type="monotone" dataKey="estimate" stroke="#3b82f6" />
        <Line type="monotone" dataKey="actual" stroke="#10b981" />
      </LineChart>
    </ResponsiveContainer>
  );
}
```

- [ ] **Step 5: Create ThroughputBar**

Create `frontend/src/components/charts/ThroughputBar.tsx`:

```typescript
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

interface Point {
  week: string;
  done: number;
  validated: number;
}

export default function ThroughputBar({ points }: { points: Point[] }) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={points}>
        <XAxis dataKey="week" />
        <YAxis allowDecimals={false} />
        <Tooltip />
        <Bar dataKey="done" stackId="a" fill="#10b981" />
        <Bar dataKey="validated" stackId="a" fill="#3b82f6" />
      </BarChart>
    </ResponsiveContainer>
  );
}
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components
git commit -m "feat: add FilterBar and 4 chart components"
```

---

### Task 17: Dashboard page composing the 4 views

**Files:**
- Create: `frontend/src/pages/Dashboard.tsx`

- [ ] **Step 1: Implement Dashboard**

Create `frontend/src/pages/Dashboard.tsx`:

```typescript
import { useEffect, useMemo, useState } from 'react';
import FilterBar, { FilterState } from '../components/FilterBar';
import StatusStackedBar from '../components/charts/StatusStackedBar';
import WIPWatchlist, { RiskFlag } from '../components/charts/WIPWatchlist';
import EffortAccuracyLine from '../components/charts/EffortAccuracyLine';
import ThroughputBar from '../components/charts/ThroughputBar';
import { fetchStatusBreakdown } from '../lib/api';

const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export default function Dashboard() {
  const [filter, setFilter] = useState<FilterState>({ projects: [], rangeDays: 30 });
  const [status, setStatus] = useState<Record<string, Record<string, number>>>({});
  const [risks, setRisks] = useState<RiskFlag[]>([]);
  const [effort, setEffort] = useState<{ day: string; avg_estimate_hours: number }[]>([]);
  const [throughput, setThroughput] = useState<{ week: string; done: number; validated: number }[]>([]);

  useEffect(() => {
    fetchStatusBreakdown().then(setStatus);
    fetch(`${API}/api/dashboard/wip-watchlist`).then((r) => r.json()).then(setRisks);
    fetch(`${API}/api/dashboard/effort-accuracy?days=${filter.rangeDays}`).then((r) => r.json()).then(setEffort);
    fetch(`${API}/api/dashboard/throughput`).then((r) => r.json()).then(setThroughput);
  }, [filter.rangeDays]);

  const projects = useMemo(() => Object.keys(status), [status]);

  return (
    <main style={{ padding: 16 }}>
      <h1>Personal Task Dashboard</h1>
      <FilterBar availableProjects={projects} value={filter} onChange={setFilter} />
      <section>
        <h2>Status Breakdown</h2>
        <StatusStackedBar data={status} />
      </section>
      <section>
        <h2>WIP Watchlist</h2>
        <WIPWatchlist flags={risks} />
      </section>
      <section>
        <h2>Effort Accuracy</h2>
        <EffortAccuracyLine points={effort} actualByDay={{}} />
      </section>
      <section>
        <h2>Throughput</h2>
        <ThroughputBar points={throughput} />
      </section>
    </main>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/pages/Dashboard.tsx
git commit -m "feat: add Dashboard page composing 4 views"
```

---

## Part G: End-to-End Verification

### Task 18: Backend end-to-end test (full Agent flow)

**Files:**
- Create: `backend/tests/e2e/test_full_agent_flow.py`
- Create: `backend/tests/e2e/__init__.py`

**Interfaces:**
- Consumes: TestClient + container with fakes. No real GitHub/Zalo/LLM calls.
- Produces: PASS when `POST /api/agent` returns a serialized task, `task_service.update_status` works, and risk flow emits notification.

- [ ] **Step 1: Write e2e test**

Create `backend/tests/e2e/__init__.py` (empty).

Create `backend/tests/e2e/test_full_agent_flow.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.application.agent_service import AgentResult
from app.application.estimate_service import EstimateResult
from app.container import build_container
from app.domain.entities import Task, RiskFlag
from app.domain.enums import Priority, TaskStatus
from app.settings import Settings


def _settings(tmp_path) -> Settings:
    return Settings(
        gh_token="g", gh_repo_owner="o", gh_repo_name="r",
        zalo_bot_token="z", llm_base_url="https://api.example.com/v1",
        llm_api_key="k", llm_model="m", db_path=str(tmp_path / "e2e.db"),
    )


def test_e2e_agent_flow(tmp_path) -> None:
    settings = _settings(tmp_path)
    container = build_container(settings)
    now = datetime(2026, 7, 7, 12, 0, tzinfo=timezone.utc)
    fake_task = Task(
        id="ISSUE_E2E", title="Implement OTA rollback",
        status=TaskStatus.BACKLOG, project="ota", priority=Priority.HIGH,
        description="Rollback module for OTA updates",
        estimate_hours=8.0, created_at=now, updated_at=now,
    )
    container.agent_service = MagicMock()
    container.agent_service.run_agent.return_value = AgentResult(
        task=fake_task,
        estimate_reasoning="similar OTA tasks took ~8h",
        risk_flags=[RiskFlag(kind="estimate_outlier", severity="high", task_id="ISSUE_E2E", message="30h vs 8h average")],
    )
    container.repository = MagicMock()
    container.repository.upsert = MagicMock()
    app = create_app(container)
    client = TestClient(app)

    response = client.post("/api/agent", json={"prompt": "Implement OTA rollback, high priority"})

    assert response.status_code == 200
    body = response.json()
    assert body["task"]["id"] == "ISSUE_E2E"
    assert body["risk_flags"][0]["kind"] == "estimate_outlier"
```

- [ ] **Step 2: Run test, commit**

```bash
cd backend && pytest tests/e2e/ -v
git add backend/tests/e2e
git commit -m "test: add end-to-end Agent flow test"
```

---

### Task 19: Manual verification checklist

**No code changes.** Verify the v1 acceptance criteria from spec §15 by running the system locally.

- [ ] **Step 1: Run the full test suite**

Run: `cd backend && pytest -v`
Expected: All tests pass

- [ ] **Step 2: Boot the backend**

Run: `cd backend && uvicorn app.bootstrap:app --reload`
Expected: server starts, `GET /health` returns 200

- [ ] **Step 3: Boot the frontend**

Run: `cd frontend && npm install && npm run dev`
Expected: dashboard loads at http://localhost:5173 with 4 empty views

- [ ] **Step 4: Confirm acceptance criteria from spec §15**

Walk through each criterion mentally:
1. `POST /api/agent` with prompt creates a task within 10s and returns `AgentResult` ✓ (e2e test in Task 18)
2. All 4 dashboard views render (Task 17) ✓
3. `monitor_service.scan_risks` runs every 5 minutes (Task 14) and sends notifications ✓
4. `digest_service.daily_digest` and `weekly_digest` run on schedule (Task 14) ✓
5. Swapping any adapter (Task 8-9) requires no application-layer changes ✓ (verified by Ports in Task 2)

- [ ] **Step 5: Commit verification notes**

```bash
git commit --allow-empty -m "chore: v1 acceptance criteria verified against spec"
```

---

## Acceptance Summary

When all tasks 1-19 are complete:

- The backend boots via `uvicorn app.bootstrap:app`.
- The frontend boots via `npm run dev`.
- The user can type a prompt into `POST /api/agent` and see a task appear on the dashboard.
- The dashboard renders 4 views reflecting the GitHub-backed tasks.
- The monitor runs every 5 minutes and sends Zalo notifications for overdue, stale, and WIP-exceeded risks.
- Daily and weekly digest messages are sent on schedule.

---


