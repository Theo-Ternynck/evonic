# Software Blueprint

## 1. Problem Understanding

The system helps Specialty Nutrition teams discover and evaluate feed additive partners.

Primary goals:

- Crawl and monitor public sources for companies, products, ingredients, certifications, distributors, and market signals.
- Build a structured database and knowledge graph of the global animal nutrition player network.
- Answer user scenarios with traceable evidence.
- Produce ranked partner shortlists, business case scenarios, landed-cost comparisons, and regulatory briefing packages.

Assumptions:

- MVP will use the uploaded Excel sources and the demo challenges from the deck.
- Production will add scheduled monitoring, governance, expert review queues, and stronger access control.
- Best-practice default stack is Python, FastAPI, PostgreSQL, Neo4j, Qdrant, Redis, MinIO, and Docker Compose.

## 2. System Design

Architecture layers:

1. Interface layer: REST API and CLI.
2. Orchestration layer: supervisor agent routes work to role agents.
3. Agent layer: specialized agents for crawl, extraction, graph, matching, business case, regulatory briefing, and QA.
4. Pipeline layer: ingestion, graph build, scenario evaluation, briefing generation.
5. Storage layer: raw object store, relational database, graph database, vector index, cache/queue.
6. Governance layer: source policy, rate limits, confidence thresholds, audit logs, human approval gates.

Why this design:

- Separates long-running ingestion from interactive user scenario work.
- Avoids one overloaded generic agent.
- Makes each agent testable and replaceable.
- Keeps every final answer grounded in citations and auditable assumptions.

## 3. Algorithm Explanation

High-level logic:

1. Load seed sources from Excel and certification exports.
2. Crawl configured public sources under allowlist and rate-limit rules.
3. Store raw HTML, PDFs, labels, and snapshots.
4. Extract companies, products, ingredients, countries, certifications, dates, claims, documents, and relationships.
5. Normalize entities and deduplicate them.
6. Write structured records to PostgreSQL.
7. Write relationships to Neo4j.
8. Embed documents and extracted snippets into Qdrant.
9. For a user scenario, retrieve structured facts, graph context, and semantic evidence.
10. Rank partners with evidence, confidence, risks, and missing data.
11. Build business scenarios and relative landed-cost comparisons.
12. Collect regulatory/quality evidence and produce an expert briefing package.
13. QA checks citations, assumptions, confidence, and human approval requirements.

Trade-offs:

- Knowledge graph adds complexity, but it is necessary for relationship visualization.
- Vector search is useful for semantic evidence, but exact partner scoring must rely on structured data.
- Level 3 autonomy is valuable later, but Level 2 orchestration is safer for the MVP.

## 4. Data Flow

Input:

- Seed websites
- FAMIQS export
- Company sites
- News and forums
- Regulatory databases
- User scenarios

Processing:

- Crawl
- Extract
- Normalize
- Resolve entities
- Build graph
- Retrieve evidence
- Match partners
- Build scenarios
- Review quality

Output:

- Network graph
- Ranked shortlist
- Business case scenarios
- Landed-cost comparison
- Regulatory briefing package
- Auditable chatbot answer

## 5. Flowchart

START
-> Load seed sources
-> Crawl public sources
-> Store raw evidence
-> Extract entities and relationships
-> Normalize and deduplicate
-> Update structured database
-> Update knowledge graph
-> Update vector index
-> Receive user scenario
-> Retrieve evidence
-> Score partner candidates
-> Generate business scenarios
-> Build regulatory package
-> Run QA and confidence checks
-> Human approval gate
-> Generate final output
END

## 6. Code Layout

See repository folders:

- `ai_orchestrator/api`: API routes and request handlers
- `ai_orchestrator/agents`: role agents
- `ai_orchestrator/domain`: shared domain models
- `ai_orchestrator/pipelines`: end-to-end workflows
- `ai_orchestrator/services`: crawler, parser, scoring, policy services
- `ai_orchestrator/storage`: database, graph, vector, object-store adapters
- `config`: source, scoring, governance, and demo challenge configuration
- `tests`: lightweight validation and future unit tests

