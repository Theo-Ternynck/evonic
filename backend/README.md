# AI Orchestrator Blueprint

Blueprint for the Specialty Nutrition partner discovery system.

The project is designed as a runnable MVP scaffold first, with a production-ready shape:

- Source ingestion from seed websites, certification exports, public web pages, and regulatory sources
- Structured company/product/certification data
- Knowledge graph and semantic retrieval boundaries
- Agentic workflow for partner matching, landed-cost scenarios, regulatory briefing, and QA
- API, CLI, Docker Compose, and test skeletons for iterative development

## Recommended Agentic Level

- MVP: Level 2 orchestrated workflow with role-based agents and human gates
- Target: Level 3 autonomous system with source monitoring, memory, re-planning, audit logs, and governance

## Quick Start

```bash
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Run the API after dependencies are installed:

```bash
uvicorn ai_orchestrator.main:app --reload
```

Run local infrastructure:

```bash
docker compose up -d postgres neo4j qdrant redis minio
```

## Key Documents

- [Blueprint](docs/BLUEPRINT.md)
- [Agent Design](docs/AGENTS.md)
- [Data Model](docs/DATA_MODEL.md)
- [Implementation Roadmap](docs/ROADMAP.md)
- [Phase 1 Ingestion](docs/PHASE1_INGESTION.md)

## Phase 1 Ingestion

Validate the provided Excel workbook without writing databases:

```bash
ai-orchestrator ingest-phase1 --dry-run
```

Write directly to PostgreSQL, Neo4j, and Qdrant:

```bash
docker compose up -d postgres neo4j qdrant redis minio
ai-orchestrator ingest-phase1
```
