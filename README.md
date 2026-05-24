# Evonic AI Orchestrator

Single monorepo for the Specialty Nutrition partner-discovery MVP.

| Path | Purpose |
|------|---------|
| `backend/` | FastAPI + agent orchestration + Phase 1 ingestion |
| `web/` | Next.js UI (deployable on Vercel) |

## Quick start (full product locally)

```bash
# Terminal 1 — API
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn ai_orchestrator.main:app --reload --port 8000

# Terminal 2 — Web UI
cd web
npm install
npm run dev
```

Open **http://localhost:3000** — the UI proxies `/api/*` to the backend.

Optional infrastructure for DB writes:

```bash
cd backend && docker compose up -d postgres neo4j qdrant redis minio
ai-orchestrator ingest-phase1
```

## Vercel (web only)

```bash
cd web
npx vercel link    # once
npx vercel deploy  # preview
```

Set `API_PROXY_TARGET` or deploy the API separately and configure rewrites.

See [Figma architecture board](https://www.figma.com/board/JDvTkm9Djap3f1XA7tWkiw/AI-Orchestrator-Architecture-Workflow).
