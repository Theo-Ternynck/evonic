# User guide — inputs & outputs

This guide explains what you enter in the **AI Orchestrator** UI, what the system searches, and what you get back.

## How the flow works

```text
You describe goal + criteria  →  Search Phase 1 market index  →  Agent pipeline  →  Results
```

1. **Intake** — You fill in what you are looking for and your must-have criteria.
2. **Search** — The backend matches your text against the FAMIQS certification index (~1,700 companies, ~7,300 ingredients, ~33,000 links).
3. **Agents** — Seven agents run in sequence (discovery → extraction → matching → scenarios → briefing → QA).
4. **Results** — Partner shortlist, landed-cost scenario options, and a regulatory briefing outline.

---

## Inputs (what you provide)

Open **http://localhost:3001** after starting the app (`./scripts/start.sh`). The first screen is the intake form.

| Field | Required | Format | Purpose |
|-------|----------|--------|---------|
| **Partnership goal** | Yes | Short title | Names your search (e.g. “New tributyrin supplier for SpeoCare T60”). |
| **Product / ingredient you need** | Yes | Free text | Main product or ingredient description; drives keyword matching. |
| **Technical specifications** | No | One requirement per line | e.g. “Minimum 60% tributyrin”, “No pesticide residues”. |
| **Target species** | No | Free text | e.g. “piglets”, “broilers” — added to search keywords. |
| **Target markets** | No | `Country:tons`, comma-separated | e.g. `US:1000, EU:500, India:500`. Tons default to 500 if omitted (`EU` only). Used for geography scoring. |
| **Must-have criteria** | No | One criterion per line | e.g. “FAMIQS certified”, “Supply to EU and US”. Boosts or flags partners in scoring. |

### Optional: demo template

Use the dropdown **“Start from a demo template”** to pre-fill the form with one of three Evonik challenge examples (SpeoCare T60, phytogenic/Eimeria, post-weaning diarrhea). You can edit any field before searching.

### What the system does with your input

- **Keywords** are built from product need, specifications, constraints, and species (words longer than 3 characters).
- **Preset keywords** apply for known demo scenario IDs (e.g. tributyrin, saponin, formic acid).
- **Markets** are compared to each company’s certified site country (with region hints for US, EU, etc.).
- **Constraints** such as “FAMIQS” increase scores when certification evidence exists.

---

## Data source searched (Phase 1 index)

The MVP searches structured data loaded from:

| Source | Content |
|--------|---------|
| `Data_Sources.xlsx` → **News sites** | 79 seed URLs for future crawling |
| `Data_Sources.xlsx` → **FAMIQS-Export** | Certified companies, ingredients, countries, certificate links |

No live web crawl runs in the MVP search step; matching is against this **Phase 1 market index**.

---

## Outputs (what you receive)

After **Start search**, the results page shows the following.

### 1. Search summary

- Your title and product need (echo of input).
- **Keywords used** — terms applied to ingredient/company matching.
- Button **New search** — return to the intake form.

### 2. Market index searched

Counts from the index (typical values):

| Metric | Typical count |
|--------|----------------|
| Source sites | 79 |
| Companies | ~1,769 |
| Ingredients | ~7,341 |
| Certification links | ~33,012 |

### 3. Partner shortlist (top 10)

Ranked table:

| Column | Meaning |
|--------|---------|
| **Company** | Certified site / company name from FAMIQS |
| **Score** | 0–100% fit based on product match, certifications, geography, constraints |
| **Rationale** | Why the score was assigned (plain-language bullets) |

If the shortlist is empty, broaden product terms or relax must-have criteria.

### 4. Landed-cost scenarios (4 options)

Relative comparison (not supplier-specific quotes):

| Setup type | Description |
|------------|-------------|
| **trade_good** | Import finished product (baseline index 1.0) |
| **toll_manufacturing** | Contract manufacturing at partner site (~0.92) |
| **joint_development** | Co-develop formulation (~1.08) |
| **own_production** | Evonik-owned asset (~1.15) |

Each card lists assumptions (partner name from #1 shortlist, tariff/freight as indices).

### 5. Regulatory briefing pack

| Section | Content |
|---------|---------|
| **Summary** | One paragraph for expert handoff |
| **Required documents** | SDS, TDS, brochure, labels, registration status, HS code |
| **Open questions** | Gaps to resolve with regulatory/quality before contacting partners |

### 6. Agent pipeline detail

Status of all seven agents:

| Agent | Role |
|-------|------|
| `source_discovery` | Reports seed source count from index |
| `extraction_normalization` | Confirms structured entities loaded |
| `entity_resolution` | Relationship counts in index |
| `partner_matching` | **Produces the shortlist** |
| `scenario_landed_cost` | **Produces scenario options** |
| `regulatory_briefing` | **Produces briefing pack** |
| `evidence_qa` | Pass / review based on evidence on shortlist |

Each row shows `status`, `confidence`, and any `next_actions` for Phase 2+ work.

---

## API input & output (for developers)

Same logic via REST:

**Input** — `POST /v1/scenarios/run`

```json
{
  "scenario_id": "search_custom_123",
  "title": "New tributyrin supplier",
  "product_need": "Tributyrin min 60 percent",
  "specifications": ["Minimum 60% tributyrin"],
  "target_species": "piglets",
  "target_markets": [
    { "country_or_region": "EU", "tons_per_year": 500 }
  ],
  "constraints": ["FAMIQS certified"]
}
```

**Output** — `AgentResult` with nested `agent_results[]`. Key payloads:

| Agent | `result` fields |
|-------|------------------|
| `partner_matching` | `shortlist[]`, `search_keywords[]`, `criteria_summary` |
| `scenario_landed_cost` | `scenario_options[]` |
| `regulatory_briefing` | `summary`, `required_documents[]`, `open_questions[]` |

Other endpoints:

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | API alive |
| `GET /v1/phase1/stats` | Index counts (dry-run parse) |
| `GET /v1/challenges` | Demo templates for the UI |
| `POST /v1/ingestion/phase1` | Write index to Postgres / Neo4j / Qdrant (needs Docker) |

Interactive docs: http://127.0.0.1:8002/docs

---

## CLI equivalent

```bash
cd backend && source .venv/bin/activate

# Validate Excel → counts only
ai-orchestrator ingest-phase1 --dry-run

# Run a fixed demo scenario (JSON to stdout)
ai-orchestrator run-demo-scenario
```

Custom criteria via CLI require calling the API or extending the CLI; the **web intake form** is the intended user path.

---

## Example: filled intake → expected output

**Input**

- Goal: New supplier for SpeoCare T60  
- Product: Tributyrin product, minimum 60% tributyrin  
- Markets: `US:1000, EU:500`  
- Criteria: `FAMIQS certified`  

**Typical output**

- Keywords: `tributyrin`, `percent`, `famiqs`, `certified`, …  
- Shortlist: up to **10** companies with scores and FAMIQS-based rationale  
- Four landed-cost scenarios with the top partner named in assumptions  
- Regulatory pack listing standard document checklist + open questions  

---

## Limits (MVP)

- Scores are **heuristic** on certification data, not live supplier quotes or full regulatory approval.
- No automatic web crawl during search; Phase 2 adds crawling and richer evidence.
- Landed costs are **relative indices**, not audited financial models.
- Human review (`evidence_qa`) is recommended before external outreach.

For architecture and roadmap, see `backend/docs/BLUEPRINT.md` and `backend/docs/ROADMAP.md`.
