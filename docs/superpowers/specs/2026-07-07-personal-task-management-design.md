# Personal Task Management System with LLM Agent — Design

**Date:** 2026-07-07
**Owner:** pmt563 (single user, multi-project)
**Status:** Draft → awaiting user review

## 1. Purpose & Scope

A personal task management system for managing many projects under one workflow. The system integrates an LLM agent that:

1. Creates tasks from natural-language prompts
2. Monitors task progress and detects risk (overdue, stale, WIP exceeded, estimate outlier)
3. Estimates effort using LLM + personal experience graphRAG + web search
4. Summarises and composes notifications in natural language
5. Pushes notifications to a Zalo Bot and the web dashboard

The system follows an Agile Kanban workflow (lean 4-state) without sprint ceremonies or full Scrum overhead, because the user is one person managing many projects.

Out of scope for v1: multi-user collaboration, authentication, mobile apps, real-time multi-device sync.

## 2. Architectural Style

Domain-Driven Design (DDD) 4-layer architecture with **ports & adapters** (hexagonal), per Eric Evans and *Growing Object-Oriented Software Guided by Tests*. Each external integration (GitHub, Zalo, LLM, graphRAG, web search) is a thin adapter that implements a port interface defined in the domain or application layer.

**Why:** five integrations + background monitor + multiple notification triggers increase coupling risk over time. Isolating the domain from day one is cheaper than refactoring later. Each adapter is replaceable (e.g. swap Zalo for Slack) by swapping one file.

```
Presentation  (React + FastAPI routes)
    │
Application   (use cases: Agent, Monitor, Notifier, Digest, Estimate)
    │
Domain        (pure Python + Pydantic: entities, policies, ports)
    │
Infrastructure(adapters: GitHub, Zalo, LLM, graphRAG, web search, DB)
```

## 3. Task Model

Flat task structure (no epic/story hierarchy). Single GitHub Project board with `Project` label to separate projects.

### Task fields

| Field          | Type    | Source                          | Notes                                  |
|----------------|---------|---------------------------------|----------------------------------------|
| `id`           | string  | GitHub node_id                  | Primary key                            |
| `title`        | text    | GitHub issue title              | Agent-generated if user writes natural language |
| `description`  | markdown | GitHub issue body             |                                        |
| `status`       | enum    | GitHub Projects v2 status field | backlog / in_progress / done / validated |
| `project`      | label   | GitHub label                    | Multi-project via label                |
| `priority`     | enum    | GitHub label (high / urgent …)  | low / medium / high / urgent           |
| `estimate_hours` | float | DB local (augment)             | Set by Agent                           |
| `actual_hours` | float   | DB local + GitHub body          | User-recorded or Agent-logged          |
| `due_date`     | date    | GitHub Projects v2 date field   | Optional                               |
| `labels`       | string[]| GitHub                           | Agent may suggest                      |
| `created_at`   | datetime | GitHub                         |                                        |
| `updated_at`   | datetime | GitHub                         |                                        |

### Lifecycle (Lean 4-state, adapted from Lean Startup)

```
backlog ──► in_progress ──► done ──► validated
   │            │            │          │
   └─ WIP       └─ stale     └─ notify  └─ notify
      warn         warn        Zalo       Zalo
```

WIP limit on `in_progress` is configurable (default 5). Exceeding it emits a `RiskFlag` from the monitor.

### Rationale for the lean shape

Burndown charts (per *Software Estimation* and other agile literature) tend to be gamed and don't explain *why* work is behind. Velocity is more informative: a 30-day line of `estimate_hours` vs `actual_hours` answers whether the Agent's estimate is becoming accurate over time. No sprint, no epic/story hierarchy — overhead is too high for one person.

## 4. Storage

Two-tier:

1. **GitHub Projects v2** is the **source of truth** for task identity, status, labels, dates. Tasks are GitHub issues on a single Project board.
2. **Local DB (SQLite, swappable to Postgres)** stores **augmentation metadata** that GitHub cannot hold or query well:
   - `task_augment` table: `task_id`, `estimate_hours`, `confidence`, `agent_reasoning`, `risk_flags[]`, `created_at`
   - `notification_log`: which notifications were sent, when, what channel
   - `pending_writes` (outbox): DB-write that fails after GitHub succeeded, retried later
   - `embeddings` (optional): task title/description embeddings for similarity search in personal graphRAG
   - `app_settings`: WIP limit, digest schedule, LLM model choice

### Sync model — Agent is the single writer

The Agent is the **only component that writes to GitHub**. Every status / label / assignment change goes through the Agent (via UI or chat). The backend does **not** poll GitHub, **does not** receive webhooks, and **does not** run a background sync job.

**Why no sync:** the system enforces "edit via Agent" by design. If the user edits a task directly on GitHub, the system would not see it — but that workflow is off-path, so state remains consistent.

**Read path:** dashboard reads from `LocalTaskRepository`. The local DB mirrors the truth it needs (status, project, dates); GitHub is the public record.

## 5. LLM Agent Pipeline

When a user prompt arrives at `POST /api/agent`:

```
1. PLAN       LanguageModel.parse(prompt) -> TaskDraft(title, project_hint, priority_hint)
2. ESTIMATE   ExperienceStore.query(similar_tasks) -> historical_hours
              if low confidence: WebSearch.query(refs) -> external_hint
              LanguageModel.merge(historical, external) -> estimate_hours, confidence
3. RISK CHECK domain.is_wip_exceeded(...); domain.is_estimate_outlier(...)
4. WRITE      TaskTracker.create(draft) -> github_id   # GitHub adapter
              TaskRepository.upsert(augment_metadata)    # local DB
5. RESPOND    AgentResult(task_summary, estimate_reasoning, risk_flags)
```

### Configuration of LLM calls

- `LANGUAGE_MODEL_BACKEND` env var: `claude`, `openai`, `ollama` …
- Model name in env. API keys in `.env` (per project rule).
- Default retry policy: 2 retries, exponential backoff (1s / 3s / 9s), then degrade gracefully (return empty result with `confidence=0` instead of crash).

## 6. Monitor Service

`monitor_service.scan_risks()` runs every 5 minutes via APScheduler:

1. Read all tasks from `LocalTaskRepository`
2. Apply domain policies: `is_overdue`, `is_stale(days=7)`, `is_wip_exceeded(limit)`, `is_estimate_outlier(historical_avg, threshold=3.0)`
3. Emit `RiskFlag[]`
4. Pass each risk to `notification_service.dispatch` (which formats and sends)

Tasks to monitor: `in_progress` for stale, all for overdue, all for estimate-outlier, count-based for WIP.

## 7. Notifications

Four triggers, all routed through `notification_service`:

| Trigger                      | Schedule                  | Source            | Target            |
|------------------------------|---------------------------|-------------------|-------------------|
| Deadline / overdue           | realtime per `scan_risks` | monitor_service   | dashboard + Zalo |
| Risk detected                | realtime per `scan_risks` | monitor_service   | dashboard + Zalo |
| Daily digest                 | 09:00 local (configurable)| digest_service    | dashboard + Zalo |
| Weekly digest (Sprint-style retro) | Monday morning     | digest_service    | dashboard + Zalo |

The Notifier is a port with two adapters:

- `ZaloNotifier` — Zalo Official Account Bot API (requires OA bot token)
- `WebSocketNotifier` — pushes to frontend dashboard in real time

Agent LLM formats all notification bodies in English natural language; the trigger details and aggregated numbers come from `monitor_service` / `digest_service`.

## 8. Dashboard

Single page with 4 views, controlled by one filter bar (project multi-select, time range 7d/30d/90d/All).

### View 1: Status Breakdown (stacked bar)
X-axis: project. Y-stacks: count of tasks in each status. Answers: *Which projects are blocked on in_progress? Which have too much backlog?*

### View 2: WIP Watchlist (table + flags)
Rows: tasks in `in_progress` for more than `X` days (default 7) **or** with `due_date` within 24/48h **or** with Agent-attached `RiskFlag`. Columns: title, project, age, priority, risk reason. **Not a chart** — a clear list.

### View 3: Effort Accuracy (line chart, 30-day rolling)
Two lines, X-axis: day, Y: average hours:
- `estimate_hours` per task
- `actual_hours` per task

Answers: *Is the Agent's estimate getting more accurate over time?* Replaces burndown (which is gameable).

### View 4: Throughput (bar chart)
Bars: count of tasks reaching `done` and `validated` per week, grouped by project. Answers: *Which projects are progressing, which are stalled?*

### Top KPI (single hero number)
- "% validated / total" or "open task count" — one number at the very top.

### Frontend stack
- React + Vite
- **Recharts** for charts (bar / line / stacked-bar; React-native, MIT)
- WebSocket clients for `/ws/notifications`
- Chat panel for Agent

## 9. Ports (interfaces) — defined once, implemented N times

The application layer depends on these Protocols; infrastructure provides concrete classes.

| Port                  | Implementations                                          |
|-----------------------|----------------------------------------------------------|
| `TaskRepository`      | `LocalTaskRepository` (SQLAlchemy on SQLite/Postgres)   |
| `TaskTracker`         | `GitHubTaskTracker` (GitHub GraphQL API, Projects v2)    |
| `Notifier`            | `ZaloNotifier`, `WebSocketNotifier`                     |
| `LanguageModel`       | `ClaudeLanguageModel`, `OpenAILanguageModel`, `OllamaLanguageModel` |
| `ExperienceStore`     | `GraphRAGExperienceStore` (or fallback `LocalEmbeddingStore`) |
| `WebSearch`           | `TavilyWebSearch`, `GoogleWebSearch`                    |

## 10. Error Handling & Resilience

- **GitHub rate limit** — back-off via `tenacity`, exponential 1/3/9s up to 3 retries; on hard limit, queue write to `pending_writes`, surface warning on dashboard.
- **GitHub write OK, local DB fail** — outbox pattern: write to `pending_writes`, retry in background. Dashboard shows degraded if pending > N.
- **LLM timeout** — return `estimate=None, confidence=0` with `reasoning="LLM unavailable"`. UI shows manual estimate placeholder.
- **Zalo failure** — log to `notification_log`, retry 1/5/15 min from queue. Never blocks main flow.
- **WebSocket disconnect** — client reconnects with back-off and resubmits its `last_event_id`; server replays events from an in-memory ring buffer since that id; if events have aged out, dashboard shows a "missed events — refresh data" banner instead.

## 11. Testing Strategy

- **Domain layer** — pure unit tests, 100% coverage. No mocks.
- **Application layer** — tests use in-memory `TaskRepository` and `FakeGitHub`, `FakeZalo`, `FakeLLM`, `FakeGraphRAG`, `FakeWebSearch`.
- **Adapters** — integration tests against GitHub sandbox repo + Zalo test bot (when credentials available). LLM adapter tests call a real model with short fixed prompts.
- **API** — FastAPI `TestClient` end-to-end: user prompt → task created → notification logged.
- **Frontend** — render smoke test per component, no detailed unit tests in v1.

## 12. Repo Layout

```
backend/
  pyproject.toml
  .env.example
  app/
    domain/
      entities.py
      enums.py
      policies.py
      ports.py                # Protocol interfaces
    application/
      agent_service.py
      task_service.py
      monitor_service.py
      notification_service.py
      digest_service.py
      estimate_service.py
    infrastructure/
      db/                    # SQLAlchemy models + LocalTaskRepository
      github/                # GitHubTaskTracker (PyPI: PyGithub or graphql-core)
      zalo/                  # ZaloNotifier (OA Bot API)
      llm/                   # ClaudeLanguageModel, OpenAILanguageModel
      graphrag/              # GraphRAGExperienceStore
      websearch/             # TavilyWebSearch
    api/
      main.py
      routes/
        agent.py             # POST /api/agent, WebSocket /ws/agent
        tasks.py
        dashboard.py         # GET /api/dashboard/{view}
        notifications.py     # WebSocket /ws/notifications
    scheduler.py             # APScheduler for monitor_service
  tests/

frontend/
  package.json
  vite.config.ts
  src/
    pages/
      Dashboard.tsx
      Chat.tsx
    components/
      charts/
        StatusStackedBar.tsx
        WIPWatchlist.tsx
        EffortAccuracyLine.tsx
        ThroughputBar.tsx
      FilterBar.tsx
      ChatPanel.tsx
    lib/
      api.ts
      ws.ts
docs/
  superpowers/specs/         # this file lives here
```

## 13. Resolved Decisions (locked in during brainstorming, 2026-07-07)

- **graphRAG:** not available for v1. Ships as `NullExperienceStore` (see §5 / §9). Adapter ready to be swapped when ready.
- **LLM:** OpenAI-compatible protocol — `OpenAICompatibleLanguageModel` accepts `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` via env. Works against OpenAI, Ollama, vLLM, LMStudio, or any provider speaking the protocol.
- **GitHub Project board:** system bootstraps one on first run using `GH_TOKEN` (PAT) from `.env` with `project` scope.
- **Zalo OA Bot:** token in `.env` as `ZALO_BOT_TOKEN`.
- **DB:** SQLite local file (default `task.db`). Postgres upgrade path documented but not built.
- **Auth:** none in v1. Single user, PAT is the credential.
- **UI language:** English. Notification bodies LLM-generated in English (configurable later).

## 14. Out of Scope (v1)

- Sprint planning, story points, burndown
- Epic / story / sub-task hierarchy
- Multi-user collaboration, roles
- Mobile apps
- Calendar integration beyond `due_date`
- Recurring tasks

## 15. Acceptance Criteria

The v1 system is considered "done working" when:

1. User can type a natural-language prompt on the dashboard chat → task is created on GitHub Projects v2 within 10s, with status, priority, project label, and an estimate with reasoning shown.
2. Dashboard renders all 4 views with real data and the WIP watchlist reflects the Agent's current risk findings.
3. `monitor_service` detects an overdue task and a Zalo Bot message is sent within 5 minutes of the detection.
4. Daily digest at 09:00 (configurable) and weekly digest on Monday morning land in Zalo Bot in English natural language.
5. All adapters (GitHub, Zalo, LLM, graphRAG, web search) can be swapped without changing application code.
