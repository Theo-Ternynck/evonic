# Agent Design

## Recommended Agent Count

Target system: 8 logical agents.

MVP: 6 agents by combining source discovery with extraction, and regulatory briefing with QA.

## Agents

1. Supervisor Orchestrator
   - Owns state, plans workflow, routes tasks, asks clarification questions, applies human gates.

2. Source Discovery and Crawl Agent
   - Starts from seed sources, discovers new sources, respects crawl policy, stores raw pages.

3. Extraction and Normalization Agent
   - Extracts structured facts from HTML, PDFs, spreadsheets, and labels.

4. Entity Resolution and Ontology Agent
   - Deduplicates companies and products, maps ingredients to categories, creates graph links.

5. Partner Matching Agent
   - Scores suppliers against product, geography, certification, evidence, and relationship criteria.

6. Scenario and Landed Cost Agent
   - Builds trade-good, toll-manufacturing, joint-development, and own-production scenarios.

7. Regulatory Briefing Agent
   - Collects SDS, TDS, brochures, labels, registration status, HS codes, and open expert questions.

8. Evidence and QA Reviewer Agent
   - Validates citations, checks confidence, flags missing data, and blocks unsupported claims.

## Agent Contract

Every agent receives:

- `task_id`
- `scenario`
- `context`
- `evidence`
- `constraints`

Every agent returns:

- `status`
- `result`
- `evidence`
- `confidence`
- `risks`
- `next_actions`

