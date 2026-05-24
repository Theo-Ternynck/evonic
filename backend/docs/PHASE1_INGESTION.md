# Phase 1 Ingestion

Phase 1 turns the provided Excel workbook into canonical records and writes them directly to:

- PostgreSQL: source of truth tables
- Neo4j: company-ingredient-certification graph
- Qdrant: searchable payload index

## Input

Default workbook:

`/Users/fatima/Library/Mobile Documents/com~apple~CloudDocs/CDI/Data Sources.xlsx`

Sheets:

- `News sites`
- `FAMIQS-Export`

## Dry Run

Use dry run to validate parsing and normalization without databases:

```bash
ai-orchestrator ingest-phase1 --dry-run
```

Expected current summary from the provided workbook:

- 79 source sites
- 1,769 canonical company-location records
- 7,341 normalized ingredients
- 33,012 deduplicated company-ingredient-certification relationships

## Direct Write

Start infrastructure:

```bash
docker compose up -d postgres neo4j qdrant redis minio
```

Run ingestion:

```bash
ai-orchestrator ingest-phase1
```

Or use the API:

```bash
curl -X POST http://localhost:8000/v1/ingestion/phase1 \
  -H 'Content-Type: application/json' \
  -d '{"dry_run": false}'
```

## PostgreSQL Tables

- `source_sites`
- `companies`
- `ingredients`
- `certification_relationships`

## Neo4j Nodes

- `SourceSite`
- `Company`
- `Country`
- `Ingredient`
- `AdditiveCategory`
- `Certification`

## Neo4j Relationships

- `Company -[:LOCATED_IN]-> Country`
- `Ingredient -[:BELONGS_TO]-> AdditiveCategory`
- `Company -[:CERTIFIED_BY]-> Certification`
- `Company -[:CAN_SUPPLY]-> Ingredient`

## Qdrant Collection

Collection: `phase1_market_index`

The Phase 1 implementation uses deterministic hash embeddings to keep the write path real before an external embedding model is configured. Replace `HashEmbeddingService` with a semantic embedding provider before production retrieval.

