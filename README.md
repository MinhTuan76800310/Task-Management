# Personal Task Management

A Kanban-style personal task manager with a Python/FastAPI backend, a React/Vite
frontend, and integrations for GitHub Projects v2, Zalo OA, and an LLM agent that
turns plain-language prompts into sized tasks.

## Architecture

```
+------------------+      +-----------------------+
|   React + Vite   | <--> |   FastAPI backend     |
|   (frontend/)    |      |   (backend/)          |
+------------------+      +-----+----------+------+
                                |          |
                  +-------------+          +-------------+
                  |                                   |
          +-------v-------+                   +-------v-------+
          | GitHub        |                   | Zalo OA       |
          | Projects v2   |                   | Bot           |
          +---------------+                   +---------------+
                                |
                       +--------v--------+
                       | APScheduler     |
                       | (monitor / sync)|
                       +-----------------+
```

- **Domain layer** (`backend/app/domain/`) — pure Python, no infra/IO imports.
- **Application layer** (`backend/app/application/`) — orchestrates use cases.
- **Infrastructure layer** (`backend/app/infrastructure/`) — GitHub, Zalo, persistence adapters.
- **API layer** (`backend/app/api/`) — FastAPI routes + WebSocket.

## Prerequisites

- Python 3.12+
- Node 18+ (tested on 22)
- A GitHub personal access token with `project` and `repo` scopes
- A Zalo OA bot token and at least one `user_id` to receive DMs
- An OpenAI-compatible LLM endpoint (any provider, base URL + key)

## Setup

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Frontend

```bash
cd frontend
npm install
```

### 3. Environment variables

Copy `.env.example` to `.env` at the repo root and fill in:

```bash
GH_TOKEN='ghp_xxx'                # GitHub PAT with project + repo scope
GH_REPO_OWNER=your-github-username
GH_REPO_NAME=Task-Management
GH_PROJECT_NODE_ID=                # leave blank; auto-bootstrapped on first run

ZALO_BOT_TOKEN='bot_token_here'
ZALO_DEFAULT_USER_ID='your_zalo_user_id'

LLM_BASE_URL='https://api.openai.com/v1'
LLM_API_KEY='sk-xxx'
LLM_MODEL='gpt-4o-mini'

DB_PATH=task.db
ENABLE_SCHEDULER=true
```

`.env` is in `.gitignore` — **never commit it**.

### 4. GitHub Project v2

The backend auto-creates a Project v2 on first launch if `GH_PROJECT_NODE_ID` is
blank. To use an existing project, create one at
<https://github.com/users/your-username/projects> and paste its node ID
(GraphQL: `query { user(login:"...") { projectV2(number:N) { id } } }`) into
`GH_PROJECT_NODE_ID`.

The Project must have a single-select `Status` field with options:
`Backlog`, `In Progress`, `Done`, `Validated`.

### 5. Zalo OA user_id

To find your Zalo user ID:

1. Message your OA bot once.
2. Look at the OA admin webhook payload — `user_id` is in the event.
3. Paste it into `ZALO_DEFAULT_USER_ID`.

## Running

```bash
./start.sh
```

- Backend → <http://localhost:8000>
- Frontend → <http://localhost:5173>

Open the frontend, type a task prompt into the agent box
(`Implement OTA rollback, high priority, ~8h`), and the LLM will size it,
create a GitHub issue, and add it to the project as `Backlog`.

## Day-to-day flow

1. Create tasks via the agent prompt or the GitHub UI.
2. Move cards across columns: `Backlog` → `In Progress` → `Done` → `Validated`.
3. The WIP Watchlist surfaces stale/overdue/WIP-exceeded cards every interval.
4. Done tasks trigger a Zalo DM notification (deduped by TTL window).
5. The Dashboard shows status mix, effort accuracy, and weekly throughput.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest -q
```

## Project layout

```
backend/
  app/
    api/            # FastAPI routes, WebSocket
    application/    # use-case orchestration
    domain/         # entities, value objects, ports (pure)
    infrastructure/ # GitHub, Zalo, persistence adapters
  tests/
frontend/
  src/
    components/     # AgentPromptBox, FilterBar, charts/
    pages/          # Dashboard
    lib/            # api client
start.sh            # boots backend + frontend
```