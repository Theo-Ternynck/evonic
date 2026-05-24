#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_PORT="${API_PORT:-8002}"

echo "==> Backend unit tests"
cd "$ROOT/backend"
source .venv/bin/activate 2>/dev/null || {
  python3 -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]" -q
}
python -m pytest -q

echo "==> Phase 1 dry-run ingest"
ai-orchestrator ingest-phase1 --dry-run

echo "==> API smoke (requires API on port ${API_PORT})"
if curl -sf "http://127.0.0.1:${API_PORT}/health" >/dev/null; then
  curl -sf "http://127.0.0.1:${API_PORT}/v1/phase1/stats" | head -c 120
  echo
  curl -sf -X POST "http://127.0.0.1:${API_PORT}/v1/scenarios/run" \
    -H 'Content-Type: application/json' \
    -d '{"scenario_id":"speocare_t60_supplier","title":"SpeoCare T60","product_need":"Tributyrin"}' \
    | python3 -c "import sys,json; d=json.load(sys.stdin); p=next(a for a in d['result']['agent_results'] if a['agent_name']=='partner_matching'); print('shortlist:', len(p['result']['shortlist']))"
else
  echo "    (skip — start ./scripts/start.sh in another terminal)"
fi

echo "==> Done"
