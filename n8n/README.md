# Evonic n8n Orchestration

This folder contains the self-hosted n8n setup and workflow exports for the Evonic agent orchestration demo.

The web app remains the user-facing product. n8n is the workflow/control layer around the backend agents.

## What Is Included

```text
n8n/
  docker-compose.yml
  .env.example
  workflows/
    evonic-manual-orchestration.json
    evonic-agent-oriented-orchestration.json
    evonic-backend-logic-presentation.json
  presentation/
    evonic-backend-logic-simple.svg
```

The n8n local database, credentials, and execution history are not committed. Each teammate runs their own n8n instance and imports the shared workflow JSON.

## Start n8n Locally

From the repo root:

```bash
cd n8n
cp .env.example .env
docker compose up -d
```

Open:

```text
http://localhost:5678
```

On first run, n8n asks you to create a local owner account.

Then import the shared workflows:

```bash
./import-workflows.sh
```

Run `./import-workflows.sh` again whenever the workflow JSON files change. The script starts n8n if needed, copies the shared workflow exports into the container, and imports them into the local n8n database.

## Backend Requirement

The workflow expects the Evonic backend to be reachable from the n8n container at:

```text
http://host.docker.internal:8000
```

Start the app/backend separately from the repo root:

```bash
./scripts/start.sh
```

The imported workflow hardcodes `http://host.docker.internal:8000` in the **Prepare Demo Request** node because some n8n setups deny Code-node access to environment variables. If you run n8n outside Docker, change that node's `apiBaseUrl` value to:

```text
http://127.0.0.1:8000
```

## Web App Integration

`Evonic - Agent Oriented Orchestration` is also exposed as a production webhook:

```text
http://127.0.0.1:5678/webhook/evonic-agent-orchestration
```

The Next.js `/api/chat` route calls this webhook first. If n8n is not running or the webhook is inactive, it falls back to the direct backend `/v1/chat` route so the UI still works.

For local web settings, use:

```text
N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/evonic-agent-orchestration
USE_N8N_ORCHESTRATION=true
```

The import script publishes `evonicAgentOrientedV2`, so the production webhook is available after import.

## Presentation-Only Backend Logic View

Use these when you need to explain the product simply in a slide, message, or live demo without showing the full operational workflow.

```text
n8n/workflows/evonic-backend-logic-presentation.json
n8n/presentation/evonic-backend-logic-simple.svg
```

The presentation workflow is intentionally short:

```text
User Request
-> Orchestrator
-> Sources + Scraping
-> Extract + Resolve
-> Match + Score
-> QA + Product Output
-> Chatbot Agent
```

It is not meant to replace the real n8n orchestration. It is a clean visual map of the backend logic chain, including the conversational layer that answers follow-up questions from the stored product output.

## Manual Import Alternative

If the script is not available, import manually in n8n:

1. Go to **Workflows**.
2. Choose **Import from File**.
3. Select `n8n/workflows/evonic-agent-oriented-orchestration.json`.
4. Open the workflow.
5. Click **Execute workflow**.

## Recommended Workflow: Agent-Oriented v2

`evonic-agent-oriented-orchestration.json` is the preferred hackathon workflow. It keeps the current backend untouched but presents the target product as explicit agents:

```text
Manual Trigger
-> Runtime + source registry checks
-> Source Selection Agent
-> Run Current Agent Pipeline
-> Scraping Agent
-> Extraction Agent
-> Resolution Agent
-> Matching Agent
-> Scenario / Landed Cost Agent
-> Regulatory Briefing Agent
-> QA Agent
-> Final Product Output
```

The final output includes:

```text
source_selection
scraping_result_database
structured_product_database_summary
resolution_summary
partner_database_view
landed_cost_scenario_view
regulatory_briefing
qa_gate
raw_current_backend_agent_results
```

The workflow also includes a future conversational query layer:

```text
Example Follow-up Question
-> Query Understanding Agent
-> Database / Graph Lookup Agent
-> Answer Composer Agent
```

This models the expected product behavior after an initial search has populated the market intelligence result. For example, the user should later be able to ask, "Show me suppliers or customers from China." Current behavior is a placeholder over the latest workflow output; future behavior should query the stored market graph.

## Agent Status

| Agent | Current status | Future backend target |
|-------|----------------|-----------------------|
| Source Selection Agent | n8n placeholder chooses source groups from the request and Phase 1 stats. | `/v1/agents/source-selection` |
| Scraping Agent | Exposes backend `source_discovery` / `forum_crawler.py` output when available. Not full Excel-driven crawling yet. | `/v1/agents/scrape` |
| Extraction Agent | Exposes `extraction_normalization` plus Phase 1 structured counts from FAMIQS Excel parsing. | `/v1/agents/extract` |
| Resolution Agent | Exposes `entity_resolution` summary from the combined backend pipeline. | `/v1/agents/resolve` |
| Matching Agent | Exposes `partner_matching`, including shortlist, candidates/intel, graph data when available. | `/v1/agents/match` |
| Scenario / Landed Cost Agent | Exposes backend `scenario_landed_cost`, including scenario options and missing production-location questions. | `/v1/agents/scenario-landed-cost` |
| Regulatory Briefing Agent | Exposes backend `regulatory_briefing`, including required SDS/TDS/label/registration evidence and open questions. | `/v1/agents/regulatory-briefing` |
| QA Agent | Combines backend `evidence_qa` with simple n8n review checks across matching, scenario, regulatory, and scraping outputs. | `/v1/agents/evidence-qa` |
| Query Understanding Agent | Placeholder interprets one example follow-up question. | `/v1/query/understand` |
| Database / Graph Lookup Agent | Placeholder filters records already present in the workflow execution. | `/v1/query/execute` |
| Answer Composer Agent | Placeholder formats the filtered result. | `/v1/query/answer` |

The current scraping output is whatever the backend returns from `source_discovery` / `forum_crawler.py`. The full Excel-driven scraper agent and persistent queryable database are later backend refactors.

## Original Workflow v1

`evonic-manual-orchestration.json` is the simpler first workflow. It uses a manual trigger and current backend endpoints:

```text
Manual Trigger
-> Prepare Demo Request
-> Backend Health
-> Phase 1 Stats
-> Run Current Agent Pipeline
-> Source Discovery Summary
-> Partner Matching Summary
-> Evidence QA Gate
-> Final Demo Output
```

It intentionally does not refactor backend code. Today, `/v1/scenarios/run` runs the current backend pipeline and returns all agent results. n8n then exposes those results as workflow steps.

Current caveat: the pulled backend is still being debugged by the team. Depending on the active code path and API keys, `/v1/scenarios/run` may call an external LLM during extraction/classification. Use this first workflow as orchestration scaffolding until the backend path is stable.

Later, when the backend stabilizes, this can evolve into real per-agent calls:

```text
/v1/agents/source-selection
/v1/agents/scrape
/v1/agents/extract
/v1/agents/resolve
/v1/agents/match
/v1/agents/scenario-landed-cost
/v1/agents/regulatory-briefing
/v1/agents/evidence-qa
```

## Notes

- The workflow uses HTTP Request nodes for API calls.
- Code nodes only reshape JSON; they do not make network calls.
- Keep API keys in `backend/.env` or n8n credentials, never in workflow JSON.
- For a real shared deployment later, move n8n to a secured company/cloud environment and pin the n8n image version.
