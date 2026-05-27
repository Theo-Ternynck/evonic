#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -f .env ]; then
  cp .env.example .env
fi

docker compose up -d
docker compose exec -T -u root n8n mkdir -p /tmp/evonic-workflows

docker compose cp workflows/evonic-agent-oriented-orchestration.json n8n:/tmp/evonic-workflows/evonic-agent-oriented-orchestration.json
docker compose cp workflows/evonic-manual-orchestration.json n8n:/tmp/evonic-workflows/evonic-manual-orchestration.json

import_workflow() {
  local input="$1"

  if ! docker compose exec -T -u node n8n n8n import:workflow --input="$input"; then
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

cat <<'MESSAGE'

Evonic n8n workflows imported.

Open n8n:
  http://localhost:5678

Use:
  Evonic - Agent Oriented Orchestration

Before executing the workflow, make sure the Evonic backend is running:
  http://127.0.0.1:8000/health
MESSAGE
