#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -f .env ]; then
  cp .env.example .env
fi

docker compose up -d
docker compose stop n8n

import_workflow() {
  local input="$1"

  if ! docker compose run --rm -T -u node --no-deps \
    -v "$SCRIPT_DIR/workflows:/tmp/evonic-workflows:ro" \
    n8n import:workflow --input="$input"; then
    docker compose up -d
    cat <<'MESSAGE'

Workflow import failed.

If this is the first time this n8n instance is being used, open:
  http://localhost:5678

Create the local owner account, then rerun:
  ./import-workflows.sh
MESSAGE
    exit 1
  fi
}

import_workflow /tmp/evonic-workflows/evonic-agent-oriented-orchestration.json
import_workflow /tmp/evonic-workflows/evonic-manual-orchestration.json
import_workflow /tmp/evonic-workflows/evonic-backend-logic-presentation.json

docker compose run --rm -T -u node --no-deps n8n publish:workflow --id=evonicAgentOrientedV2
docker compose up -d

cat <<'MESSAGE'

Evonic n8n workflows imported.

Open n8n:
  http://localhost:5678

Use:
  Evonic - Agent Oriented Orchestration

Presentation-only workflow:
  Evonic - Backend Logic Presentation

Before executing the workflow, make sure the Evonic backend is running:
  http://127.0.0.1:8000/health
MESSAGE
