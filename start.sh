#!/usr/bin/env bash
# Boots backend (uvicorn) and frontend (vite dev) concurrently.
# Sources .env from the repo root so secrets are available to the backend.
# Requires: python venv at backend/.venv with deps installed, node_modules in frontend/.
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

cleanup() {
  local code=$?
  if [[ -n "${BACK_PID:-}" ]]; then kill "$BACK_PID" 2>/dev/null || true; fi
  if [[ -n "${FRONT_PID:-}" ]]; then kill "$FRONT_PID" 2>/dev/null || true; fi
  exit $code
}
trap cleanup EXIT INT TERM

echo "starting backend on http://localhost:8000 ..."
(
  cd backend
  # shellcheck disable=SC1091
  source .venv/bin/activate
  exec uvicorn app.bootstrap:app --host 0.0.0.0 --port 8000 --reload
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