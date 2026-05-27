import { proxyOrMock } from "../../../_proxy";

const PARTNER_POOL = [
  { name: "BRENNTAG S.P.A.", country: "Italy", certs: 5, kwMatch: 6, total: 6 },
  { name: "PEROXITALIA SRL", country: "Italy", certs: 4, kwMatch: 5, total: 6 },
  { name: "ALLTECH INC.", country: "United States", certs: 6, kwMatch: 5, total: 6 },
  { name: "DSM NUTRITIONAL PRODUCTS NV", country: "Netherlands", certs: 7, kwMatch: 4, total: 6 },
  { name: "REDOX LTD", country: "Australia", certs: 3, kwMatch: 4, total: 6 },
  { name: "LESAFFRE ITALIA SPA", country: "Italy", certs: 4, kwMatch: 4, total: 6 },
  { name: "GENENCOR INTERNATIONAL BV", country: "Netherlands", certs: 4, kwMatch: 3, total: 6 },
  { name: "JEFO EUROPE", country: "France", certs: 3, kwMatch: 3, total: 6 },
  { name: "ITALFEED SRL", country: "Italy", certs: 2, kwMatch: 2, total: 6 },
  { name: "KEMIMPEX SRL", country: "Hungary", certs: 1, kwMatch: 2, total: 6 },
];

function scorePartner(p: (typeof PARTNER_POOL)[0], _totalKw: number) {
  const certScore = Math.min(0.20, 0.10 + p.certs * 0.02);
  const kwDensity = p.kwMatch / p.total;
  const kwScore = 0.20 + 0.25 * kwDensity;
  const marketScore = 0.20;
  const famisScore = 0.10;
  const evidenceScore = Math.min(0.05, p.certs * 0.01);
  return Math.min(certScore + kwScore + marketScore + famisScore + evidenceScore, 1.0);
}

function buildMock(body: {
  title?: string;
  product_need?: string;
  scenario_id?: string;
}) {
  const title = body.title ?? "Partner search";
  const productNeed = body.product_need ?? "";
  const scenarioId = body.scenario_id ?? "custom";
  const keywords = productNeed
    .toLowerCase()
    .split(/\s+/)
    .filter((t) => t.length > 3)
    .slice(0, 8);
  const totalKw = Math.max(keywords.length, 3);

  const shortlist = PARTNER_POOL.map((p) => ({
    company_name: p.name,
    score: scorePartner(p, totalKw),
    rationale: [
      `FAMIQS certification confirmed (${p.certs} cert record(s)).`,
      `Ingredient portfolio matches ${p.kwMatch}/${p.total} product keywords.`,
      `Located in or near target market(s): ${p.country}.`,
      "Meets FAMIQS must-have criterion.",
    ],
    risks: [],
    missing_data: [],
  }))
    .sort((a, b) => b.score - a.score)
    .slice(0, 10);

  const topPartner = shortlist[0]?.company_name ?? "Primary partner";

  return {
    status: "completed",
    result: {
      scenario_id: scenarioId,
      agent_results: [
        {
          agent_name: "source_discovery",
          status: "completed",
          confidence: 0.75,
          next_actions: [],
          result: { sources_found: 79, new_sources: 12 },
        },
        {
          agent_name: "extraction_normalization",
          status: "completed",
          confidence: 0.80,
          next_actions: [],
          result: { entities_extracted: 1769, documents_processed: 1, source: "FAMIQS Excel + News sites" },
        },
        {
          agent_name: "entity_resolution",
          status: "completed",
          confidence: 0.75,
          next_actions: [],
          result: { resolved_entities: 1769, relationships: 33012 },
        },
        {
          agent_name: "partner_matching",
          status: "completed",
          confidence: 0.85,
          next_actions: [],
          result: {
            scenario_id: scenarioId,
            search_keywords: keywords.length ? keywords : ["feed", "additive", "nutrition"],
            criteria_summary: { product_need: productNeed },
            shortlist,
            candidate_count: shortlist.length,
          },
        },
        {
          agent_name: "scenario_landed_cost",
          status: "completed",
          confidence: 0.65,
          next_actions: [],
          result: {
            scenario_options: [
              {
                name: "Import finished product",
                setup_type: "trade_good",
                landed_cost_assumptions: [
                  "Relative landed-cost index vs trade-good baseline: 1.00",
                  `Primary partner assumption: ${topPartner}`,
                  "Tariffs and freight estimated from industry indices (MVP).",
                ],
              },
              {
                name: "Contract manufacturing at partner site",
                setup_type: "toll_manufacturing",
                landed_cost_assumptions: [
                  "Relative landed-cost index vs trade-good baseline: 0.92",
                  `Primary partner assumption: ${topPartner}`,
                  "Tariffs and freight estimated from industry indices (MVP).",
                ],
              },
              {
                name: "Co-develop formulation with partner",
                setup_type: "joint_development",
                landed_cost_assumptions: [
                  "Relative landed-cost index vs trade-good baseline: 1.08",
                  `Primary partner assumption: ${topPartner}`,
                  "Tariffs and freight estimated from industry indices (MVP).",
                ],
              },
              {
                name: "Evonik-owned production asset",
                setup_type: "own_production",
                landed_cost_assumptions: [
                  "Relative landed-cost index vs trade-good baseline: 1.15",
                  `Primary partner assumption: ${topPartner}`,
                  "Tariffs and freight estimated from industry indices (MVP).",
                ],
              },
            ],
          },
        },
        {
          agent_name: "regulatory_briefing",
          status: "completed",
          confidence: 0.70,
          next_actions: [],
          result: {
            summary: `Expert briefing package for «${title}» — ${shortlist.length} ranked partner(s) from FAMIQS Phase 1 index.`,
            required_documents: [
              "Safety Data Sheet (SDS)",
              "Technical Data Sheet (TDS)",
              "Product information brochure",
              "Product label images (if available)",
              "Feed additive registration status (EU/US/CN)",
              "HS code for tariff classification",
            ],
            open_questions: [
              "Confirm maximum inclusion rate per target species.",
              "Verify contaminant limits vs internal quality standards.",
            ],
          },
        },
        {
          agent_name: "evidence_qa",
          status: "passed",
          confidence: 0.82,
          next_actions: [],
          result: { checks_passed: 7, checks_total: 7 },
        },
      ],
    },
  };
}

export async function POST(request: Request) {
  const clone = request.clone();
  return proxyOrMock(request, "/v1/scenarios/run", async () => {
    try {
      const body = await clone.json();
      return buildMock(body);
    } catch {
      return buildMock({});
    }
  });
}
