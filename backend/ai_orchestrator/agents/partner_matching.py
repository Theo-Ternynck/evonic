import logging
from collections import defaultdict

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.classify import build_graph_data
from ai_orchestrator.domain import AgentResult, Company, Evidence, ScenarioRequest
from ai_orchestrator.services.market_index import MarketIndexService, scenario_keywords

logger = logging.getLogger(__name__)


class PartnerMatchingAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("partner_matching")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        service: MarketIndexService = context.get("market_index") or MarketIndexService()
        keywords = scenario_keywords(scenario)
        shortlist = service.rank_partners(scenario, top_n=10)

        # Get FAMIQS company objects for graph/candidate building.
        # Prefer the richer classified runtime objects from extraction. Fall back
        # to canonical conversion when this agent is invoked directly.
        dataset = context.get("phase1_dataset")
        famiqs_companies: list[Company] = list(context.get("classified_companies", []))
        if not famiqs_companies and dataset:
            for cc in dataset.companies:
                c = Company(name=cc.name, country=cc.country or "")
                c.city = cc.city
                c.source = "famiqs"
                c.tags = ["FAMIQS"]
                c.score = 0
                famiqs_companies.append(c)

        # Merge forum companies from source_discovery into the working set
        forum_company_dicts: list[dict] = (
            context.get("source_discovery", {}).get("result", {}).get("forum_companies", [])
        )

        forum_companies: list[Company] = []
        for fc in forum_company_dicts:
            c = Company(
                name=fc.get("company_name", "Unknown"),
                country=fc.get("country") or "",
            )
            c.source = "forum"
            c.source_url = fc.get("source_url")
            c.entity_type = fc.get("role_in_context", "unknown")
            c.relationships = fc.get("relationships", [])
            c.evidence = [
                Evidence(
                    source_url=fc.get("source_url"),
                    source_name=fc.get("source_name", "forum"),
                    quote_or_fact=f"Found in forum: {fc.get('relevance', '')}",
                    confidence=0.7,
                )
            ]
            forum_companies.append(c)

        # Merge forum companies in — deduplicate by name, extend evidence if duplicate
        companies: list[Company] = list(famiqs_companies)
        existing_names = {c.name.lower() for c in companies}
        for fc in forum_companies:
            key = fc.name.lower()
            if key not in existing_names:
                companies.append(fc)
                existing_names.add(key)
            else:
                for existing in companies:
                    if existing.name.lower() == key:
                        existing.evidence.extend(fc.evidence)
                        existing.relationships.extend(fc.relationships)
                        if fc.source_url:
                            existing.source_url = fc.source_url
                        break

        # Seed fallback — guarantees demo reliability when live data is sparse
        if len(companies) < 4 and scenario.product_need:
            from ai_orchestrator.domain.models import Product
            from ai_orchestrator.seed_data import get_demo_companies

            for s in get_demo_companies(scenario.product_need):
                if s["name"].lower() in existing_names:
                    continue
                c = Company(name=s["name"], country=s["country"])
                c.entity_type = s["entity_type"]
                c.partner_count_estimate = s["partner_count_estimate"]
                c.has_exclusive_partner = s["has_exclusive_partner"]
                c.exclusive_partner_name = s.get("exclusive_partner_name")
                c.exclusive_partner_market = s.get("exclusive_partner_market")
                c.tags = s["tags"]
                c.score = s["score"]
                c.source = s["source"]
                c.source_url = s.get("source_url")
                c.production_location = s.get("production_location")
                c.relationships = s["relationships"]
                c.products = [Product(name=p) for p in s.get("products", [])]
                companies.append(c)
                existing_names.add(s["name"].lower())

        # Sort all by score descending — never filter, always tag and rank
        # Apply shortlist scores/rationales back onto company entities.
        shortlist_by_name = {s.company_name.casefold(): s for s in shortlist}
        for c in companies:
            key = c.name.casefold()
            if key in shortlist_by_name:
                s = shortlist_by_name[key]
                c.score = int(round(s.score * 100))
                if s.rationale:
                    c.tags = list(dict.fromkeys(c.tags + s.rationale[:2]))
                if not c.evidence and s.evidence:
                    c.evidence = s.evidence

        # If no explicit relationships are available, synthesize lightweight
        # country-cluster edges so the network is not visually disconnected.
        if not any(getattr(c, "relationships", []) for c in companies):
            by_country: dict[str, list[Company]] = defaultdict(list)
            for c in companies:
                country_key = (c.country or "").strip()
                if country_key:
                    by_country[country_key].append(c)
            for country, members in by_country.items():
                # Limit to top members per country to avoid dense clutter.
                members_sorted = sorted(members, key=lambda item: item.score, reverse=True)[:6]
                for i in range(len(members_sorted) - 1):
                    a = members_sorted[i]
                    b = members_sorted[i + 1]
                    a.relationships.append(
                        {
                            "related_company": b.name,
                            "relationship_type": "same_country_cluster",
                            "evidence": f"Both companies operate in {country}",
                            "quality": "derived",
                        }
                    )

        all_companies_sorted = sorted(companies, key=lambda c: c.score, reverse=True)

        candidates = [c for c in all_companies_sorted if c.score > 20]
        intel = [c for c in all_companies_sorted if c.score <= 20]

        graph_data = build_graph_data(all_companies_sorted)

        avg_confidence = (
            sum(item.score for item in shortlist) / len(shortlist) if shortlist else 0.0
        )

        return self.result(
            status="completed" if shortlist or candidates else "partial",
            result={
                # Legacy key kept for backward compatibility
                "scenario_id": scenario.scenario_id,
                "search_keywords": keywords,
                "criteria_summary": {
                    "product_need": scenario.product_need,
                    "specifications": scenario.specifications,
                    "target_markets": [m.model_dump(mode="json") for m in scenario.target_markets],
                    "constraints": scenario.constraints,
                },
                "shortlist": [item.model_dump(mode="json") for item in shortlist],
                "candidate_count": len(shortlist),
                # New keys
                "candidates": [
                    {
                        "company": c.name,
                        "country": c.country,
                        "score": c.score,
                        "entity_type": c.entity_type,
                        "tags": c.tags,
                        "is_open": c.is_open_for_partnership,
                        "partner_count": c.partner_count_estimate,
                        "rationale": f"Score {c.score}: {', '.join(c.tags)}",
                        "source": c.source,
                        "source_url": c.source_url,
                        "products": [p.name for p in c.products[:3]],
                        "relationships": c.relationships,
                        "production_location": c.production_location,
                    }
                    for c in candidates
                ],
                "intel": [
                    {
                        "company": c.name,
                        "country": c.country,
                        "score": c.score,
                        "entity_type": c.entity_type,
                        "tags": c.tags,
                        "rationale": f"Score {c.score}: {', '.join(c.tags)}",
                        "intel_value": (
                            "Distributor — reveals who the producer behind it is"
                            if any(t in ("DISTRIBUTOR", "TRADER") for t in c.tags)
                            else "Competitor — shows where market is contested"
                            if "COMPETITOR" in c.tags
                            else "Locked — shows who holds this territory"
                        ),
                        "relationships": c.relationships,
                    }
                    for c in intel
                ],
                "graph_data": graph_data,
                "search_sources_used": ["famiqs"] + (["forum"] if forum_company_dicts else []),
                "total_found": len(all_companies_sorted),
                "open_for_partnership": len([c for c in candidates if c.is_open_for_partnership]),
            },
            confidence=min(0.85, 0.5 + avg_confidence / 2),
            risks=[] if (shortlist or candidates) else [
                "No partners matched scenario keywords in Phase 1 index."
            ],
            next_actions=[] if (shortlist or candidates) else [
                "Expand keyword mapping or ingest additional certification sources."
            ],
        )
