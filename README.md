# Evonic AI Orchestrator

Single monorepo: **backend** (FastAPI + agents + Phase 1 data) and **web** (Next.js UI, Vercel-ready).

**User guide (inputs & outputs):** [docs/USER_GUIDE.md](docs/USER_GUIDE.md)

## Start the software (one command)

```bash
cd /home/fatima/evonic    # or your clone path
./scripts/start.sh
```

Then open **http://localhost:3000**

- API docs: http://127.0.0.1:8000/docs
- Default ports: web `3000`, API `8000` (override with `WEB_PORT` / `API_PORT`)

## Troubleshooting

**Web shows 500 / blank page:** stop dev server, then `rm -rf web/.next` and run `./scripts/start.sh` again (the start script clears `.next` automatically).

**API connection failed:** ensure backend is on port 8000 (`curl http://127.0.0.1:8000/health`).

## Test everything

With the stack running in another terminal:

```bash
./scripts/test-all.sh
```

Or manually:

```bash
cd backend && source .venv/bin/activate
python -m pytest -q
ai-orchestrator ingest-phase1 --dry-run
ai-orchestrator run-demo-scenario
```

In the UI: describe your goal and criteria → **Start search** → review shortlist, landed-cost scenarios, and regulatory briefing (see [user guide](docs/USER_GUIDE.md)).

## Optional: databases (full Phase 1 write)

```bash
cd backend
docker compose up -d
ai-orchestrator ingest-phase1
```

## Optional: n8n orchestration

The repo includes a self-hosted n8n setup and importable agent orchestration workflows under `n8n/`.

```bash
cd n8n
cp .env.example .env
docker compose up -d
```

Then open http://localhost:5678, create the local n8n owner account, run `./import-workflows.sh`, and execute `Evonic - Agent Oriented Orchestration`.

The web UI calls the n8n production webhook first:

```text
http://127.0.0.1:5678/webhook/evonic-agent-orchestration
```

If n8n is unavailable, the UI falls back to the direct backend chat route.

## Deploy web to Vercel

```bash
npx vercel login          # once
./scripts/deploy-vercel.sh
```

Set `API_PROXY_TARGET` in the Vercel project to your hosted API URL.

## Push to GitHub

```bash
git remote add origin https://github.com/YOU/evonic.git
git push -u origin main
```

## Layout

| Path | Role |
|------|------|
| `backend/` | Python API, agents, `Data_Sources.xlsx`, Docker |
| `web/` | Next.js dashboard |
| `scripts/start.sh` | Run API + UI together |
