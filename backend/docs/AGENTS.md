# Agent Design

## Recommended Agent Count

Target system: 8 logical backend agents, with n8n as the orchestration and demonstration layer.

Current MVP backend: 7 internal agents. Source selection is still represented in n8n as an orchestration step before the backend pipeline, while follow-up query understanding / database lookup / answer composition are n8n placeholders until the persistent query layer exists.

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
