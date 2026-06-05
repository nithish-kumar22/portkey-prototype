#!/usr/bin/env bash
# Portkey AutoOps — one-command dev launcher (backend :8000 + frontend :5173).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- Backend ---------------------------------------------------------------
cd "$ROOT/backend"
if [ ! -d .venv ]; then
  echo "[autoops] creating python venv..."
  python3.13 -m venv .venv 2>/dev/null || python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
[ -f .env ] && set -a && source .env && set +a || true
echo "[autoops] starting backend on http://127.0.0.1:8000"
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# --- Frontend --------------------------------------------------------------
cd "$ROOT/frontend"
if [ ! -d node_modules ]; then
  echo "[autoops] installing frontend deps..."
  npm install
fi
echo "[autoops] starting frontend on http://localhost:5173"
npm run dev &
FRONTEND_PID=$!

trap 'echo "[autoops] shutting down..."; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true' INT TERM EXIT
wait
