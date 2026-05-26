#!/usr/bin/env bash
# Start Evonic AI Orchestrator (API + web UI)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-3000}"
VENV="$ROOT/backend/.venv"
VENV_MARKER="$VENV/.evonic-venv-ready"

python_is_compatible() {
  "$1" - <<'PY' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
}

node_is_compatible() {
  "$1" -e '
const [major, minor] = process.versions.node.split(".").map(Number);
process.exit(
  (major === 18 && minor >= 18) || (major === 19 && minor >= 8) || major >= 20
    ? 0
    : 1
);
' >/dev/null 2>&1
}

find_python() {
  if [[ -n "${PYTHON_BIN:-${PYTHON:-}}" ]]; then
    local requested="${PYTHON_BIN:-${PYTHON:-}}"
    if command -v "$requested" >/dev/null 2>&1; then
      requested="$(command -v "$requested")"
    fi
    if [[ -x "$requested" ]] && python_is_compatible "$requested"; then
      printf '%s\n' "$requested"
      return
    fi
    return 1
  fi

  local candidate
  for candidate in python3.12 python3.11 python3 "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"; do
    if command -v "$candidate" >/dev/null 2>&1; then
      candidate="$(command -v "$candidate")"
    fi
    if [[ -x "$candidate" ]] && python_is_compatible "$candidate"; then
      printf '%s\n' "$candidate"
      return
    fi
  done

  return 1
}

find_node() {
  if [[ -n "${NODE_BIN:-}" ]]; then
    local requested="$NODE_BIN"
    if command -v "$requested" >/dev/null 2>&1; then
      requested="$(command -v "$requested")"
    fi
    if [[ -x "$requested" ]] && node_is_compatible "$requested"; then
      printf '%s\n' "$requested"
      return
    fi
    return 1
  fi

  local candidate
  for candidate in "$(command -v node || true)" "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node"; do
    if [[ -x "$candidate" ]] && node_is_compatible "$candidate"; then
      printf '%s\n' "$candidate"
      return
    fi
  done

  return 1
}

venv_is_ready() {
  [[ -x "$VENV/bin/python" ]] || return 1
  python_is_compatible "$VENV/bin/python" || return 1
  [[ -f "$VENV_MARKER" ]] || return 1
  [[ "$(venv_marker_value "$VENV/bin/python")" == "$(cat "$VENV_MARKER")" ]]
}

venv_marker_value() {
  "$1" - "$ROOT/backend/pyproject.toml" <<'PY'
import hashlib
import pathlib
import sys

pyproject = pathlib.Path(sys.argv[1])
digest = hashlib.sha256(pyproject.read_bytes()).hexdigest()
version = ".".join(map(str, sys.version_info[:3]))
print(f"{version}:{digest}")
PY
}

PYTHON_BIN="$(find_python)" || {
  echo "ERROR: backend requires Python >= 3.11. Set PYTHON_BIN=/path/to/python3.11 and rerun."
  exit 1
}

NODE_BIN="$(find_node)" || {
  echo "ERROR: Next.js requires Node ^18.18.0, ^19.8.0, or >=20.0.0."
  echo "       Current shell node: $(node -v 2>/dev/null || echo 'not found')"
  echo "       Set NODE_BIN=/path/to/compatible/node and rerun."
  exit 1
}

export PATH="$(dirname "$NODE_BIN"):$PATH"

echo "==> Evonic AI Orchestrator"
echo "    API: http://127.0.0.1:${API_PORT}"
echo "    UI:  http://localhost:${WEB_PORT}"
echo "    Python: $("$PYTHON_BIN" -V 2>&1)"
echo "    Node:   $("$NODE_BIN" -v)"

if [[ -d "$VENV" ]] && ! venv_is_ready; then
  echo "==> Rebuilding repo-local Python venv (missing deps or Python < 3.11)..."
  rm -rf "$VENV"
fi

if [[ ! -d "$VENV" ]]; then
  echo "==> Creating Python venv..."
  "$PYTHON_BIN" -m venv "$VENV"
  "$VENV/bin/python" -m pip install -e "$ROOT/backend/.[dev]" -q
  venv_marker_value "$VENV/bin/python" > "$VENV_MARKER"
fi

if [[ ! -d "$ROOT/web/node_modules" ]]; then
  echo "==> Installing web dependencies..."
  (cd "$ROOT/web" && npm install)
fi

export API_PROXY_TARGET="http://127.0.0.1:${API_PORT}"

trap 'kill $(jobs -p) 2>/dev/null || true' EXIT

(
  cd "$ROOT/backend"
  source "$VENV/bin/activate"
  exec python -m uvicorn ai_orchestrator.main:app --reload --host 127.0.0.1 --port "$API_PORT"
) &

sleep 2

# Avoid stale webpack cache (500: __webpack_modules__ is not a function)
rm -rf "$ROOT/web/.next"

(
  cd "$ROOT/web"
  exec npm run dev -- --port "$WEB_PORT"
) &

wait
