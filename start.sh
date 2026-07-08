#!/usr/bin/env bash
# Boots backend (uvicorn) and frontend (vite dev) concurrently.
# Sources .env from the repo root so secrets are available to the backend.
# On first run it creates backend/.venv and installs deps from pyproject.toml.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
else
  echo "warning: .env not found at repo root — backend will use defaults" >&2
fi

# --- Backend venv + deps ---
if [[ ! -d backend/.venv ]]; then
  echo "creating backend/.venv ..."
  python3 -m venv backend/.venv
fi

# shellcheck disable=SC1091
source backend/.venv/bin/activate

# Ensure the backend package itself + its runtime deps are installed.
# `pip install -e .` reads pyproject.toml and pulls everything in [project].
NEEDS_INSTALL=0
if ! python -c "import fastapi" >/dev/null 2>&1; then NEEDS_INSTALL=1; fi
if ! python -c "import uvicorn" >/dev/null 2>&1; then NEEDS_INSTALL=1; fi
if (( NEEDS_INSTALL )); then
  echo "installing backend deps from backend/pyproject.toml ..."
  pip install --upgrade pip >/dev/null
  # [dev] pulls in pytest + pytest-asyncio used by backend/tests.
  pip install -e 'backend[dev]'
fi

# --- Frontend deps ---
if [[ ! -d frontend/node_modules ]]; then
  echo "installing frontend deps (npm install) ..."
  (cd frontend && npm install)
fi

cleanup() {
  local code=$?
  if [[ -n "${BACK_PID:-}" ]] && kill -0 "$BACK_PID" 2>/dev/null; then
    kill "$BACK_PID" 2>/dev/null || true
    wait "$BACK_PID" 2>/dev/null || true
  fi
  if [[ -n "${FRONT_PID:-}" ]] && kill -0 "$FRONT_PID" 2>/dev/null; then
    kill "$FRONT_PID" 2>/dev/null || true
    wait "$FRONT_PID" 2>/dev/null || true
  fi
  exit $code
}
trap cleanup EXIT INT TERM

echo "starting backend on http://localhost:8000 ..."
(
  cd backend
  exec uvicorn app.bootstrap:app --host 0.0.0.0 --port 8000
) &
BACK_PID=$!

echo "starting frontend on http://localhost:5173 ..."
(
  cd frontend
  exec npm run dev
) &
FRONT_PID=$!

echo "backend pid=$BACK_PID  frontend pid=$FRONT_PID  (Ctrl+C to stop both)"
wait