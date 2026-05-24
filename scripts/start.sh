#!/usr/bin/env bash
# Start Evonic AI Orchestrator (API + web UI)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_PORT="${API_PORT:-8002}"
WEB_PORT="${WEB_PORT:-3001}"

echo "==> Evonic AI Orchestrator"
echo "    API: http://127.0.0.1:${API_PORT}"
echo "    UI:  http://localhost:${WEB_PORT}"

if [[ ! -d "$ROOT/backend/.venv" ]]; then
  echo "==> Creating Python venv..."
  python3 -m venv "$ROOT/backend/.venv"
  "$ROOT/backend/.venv/bin/pip" install -e "$ROOT/backend/.[dev]" -q
fi

if [[ ! -d "$ROOT/web/node_modules" ]]; then
  echo "==> Installing web dependencies..."
  (cd "$ROOT/web" && npm install)
fi

export API_PROXY_TARGET="http://127.0.0.1:${API_PORT}"

trap 'kill $(jobs -p) 2>/dev/null || true' EXIT

(
  cd "$ROOT/backend"
  source .venv/bin/activate
  exec uvicorn ai_orchestrator.main:app --reload --host 127.0.0.1 --port "$API_PORT"
) &

sleep 2

# Avoid stale webpack cache (500: __webpack_modules__ is not a function)
rm -rf "$ROOT/web/.next"

(
  cd "$ROOT/web"
  exec npm run dev -- --port "$WEB_PORT"
) &

wait
