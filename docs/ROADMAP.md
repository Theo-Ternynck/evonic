# Implementation Roadmap

## Phase 1: Runnable MVP

- Load Excel seed sources and FAMIQS export.
- Create canonical company, ingredient, certification records.
- Build simple graph from FAMIQS relationships.
- Add scenario intake endpoint.
- Implement partner scoring stub with explainable weights.
- Return ranked shortlist with citations.

## Phase 2: Web Ingestion

- Add domain-aware crawler.
- Add HTML/PDF parsing.
- Store raw snapshots.
- Add source provenance and confidence scoring.
- Add vector index ingestion.

## Phase 3: Scenario and Business Case

- Add tariff and HS-code data adapters.
- Add landed-cost assumptions.
- Compare trade good, toll manufacturing, joint development, and own production.
- Export scenario comparison.

## Phase 4: Regulatory Briefing

- Collect SDS, TDS, brochures, labels, and registration status.
- Generate expert briefing packages.
- Add human approval queue.

## Phase 5: Level 3 Operation

- Scheduled monitoring.
- New-source discovery.
- Change detection.
- Re-planning and retry logic.
- Governance dashboards.
- Expert feedback loop.

