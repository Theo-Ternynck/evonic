import asyncio
import logging
import urllib.parse
from collections import defaultdict
from typing import Dict, List

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.agents.live_search_agent import LiveSearchAgent
from ai_orchestrator.classify import build_graph_data
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import (
    AgentResult,
    Company,
    CompanyProfile,
    Evidence,
    Product,
    ScenarioRequest,
)
from ai_orchestrator.services.market_index import MarketIndexService, scenario_keywords

logger = logging.getLogger(__name__)


def _google_search_url(query: str) -> str:
    return "https://www.google.com/search?q=" + urllib.parse.quote(query)


def _product_local_name(company: Company, product_need: str) -> str:
    if getattr(company, "product_local_name", None):
        return getattr(company, "product_local_name")
    if company.products:
        return company.products[0].name
    return product_need


def _ensure_url_fallbacks(company: Company, product_need: str) -> None:
    website_url = getattr(company, "website_url", None) or (
        str(company.website) if company.website else None
    )
    product_url = getattr(company, "product_url", None)
    product_name = _product_local_name(company, product_need)

    if not website_url:
        website_url = _google_search_url(f"{company.name} feed additives")
    if not product_url:
        product_url = _google_search_url(f"{company.name} {product_need} feed additive")

    object.__setattr__(company, "website_url", website_url)
    object.__setattr__(company, "product_url", product_url)
    object.__setattr__(company, "product_local_name", product_name)
    object.__setattr__(
        company,
        "exclusivity_candidate",
        getattr(company, "exclusivity_candidate", company.partner_count_estimate <= 2),
    )


def _company_from_live_profile(profile: CompanyProfile) -> Company:
    company = Company(
        name=profile.company_name,
        country=profile.country,
        website=profile.website_url,
    )
    company.entity_type = profile.company_type
    company.partner_count_estimate = profile.partnership_count
    company.partnership_available = profile.available_for_partnership
    company.score = profile.score
    company.source = "live_search"
    company.source_url = str(profile.product_url)
    company.production_location = profile.country
    company.products = [Product(name=profile.product_local_name)]
    company.tags = [
        profile.company_type.upper(),
        "AVAILABLE" if profile.available_for_partnership else "NOT AVAILABLE",
    ]

    object.__setattr__(company, "lat", profile.lat)
    object.__setattr__(company, "lng", profile.lng)
    object.__setattr__(company, "website_url", str(profile.website_url))
    object.__setattr__(company, "product_url", str(profile.product_url))
    object.__setattr__(company, "product_local_name", profile.product_local_name)
    object.__setattr__(company, "exclusivity_candidate", profile.exclusivity_candidate)
    object.__setattr__(
        company,
        "production_capacity_tons_year",
        profile.production_capacity_tons_year,
    )
    object.__setattr__(company, "markets_active", profile.markets_active)
    return company


class PartnerMatchingAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("partner_matching")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        service: MarketIndexService = context.get("market_index") or MarketIndexService()
        keywords = scenario_keywords(scenario)
        shortlist = service.rank_partners(scenario, top_n=10)
        target_markets = [market.country_or_region for market in scenario.target_markets]

        live_profiles: List[CompanyProfile] = []
        live_enabled = (
            scenario.product_need
            and get_settings().enable_live_source_discovery
            and not context.get("skip_live_enrichment")
        )
        if live_enabled:
            try:
                live_profiles = await asyncio.wait_for(
                    asyncio.to_thread(
                        LiveSearchAgent().search,
                        scenario.product_need,
                        target_markets,
                    ),
                    timeout=2.0,
                )
            except asyncio.TimeoutError:
                logger.warning("Live search timed out for %s", scenario.product_need)
            except Exception as exc:
                logger.warning("Live search failed for %s: %s", scenario.product_need, exc)
        live_companies = [_company_from_live_profile(profile) for profile in live_profiles]

        # Get FAMIQS company objects for graph/candidate building.
        # Prefer the richer classified runtime objects from extraction. Fall back
        # to canonical conversion when this agent is invoked directly.
        dataset = context.get("phase1_dataset") or getattr(service, "dataset", None)
        famiqs_companies: List[Company] = list(context.get("classified_companies", []))
        if not famiqs_companies and dataset:
            for cc in dataset.companies:
                c = Company(name=cc.name, country=cc.country or "")
                c.city = cc.city
                c.source = "famiqs"
                c.tags = ["FAMIQS"]
                c.score = 0
                famiqs_companies.append(c)

        # Merge forum companies from source_discovery into the working set
        forum_company_dicts: List[dict] = (
            context.get("source_discovery", {}).get("result", {}).get("forum_companies", [])
        )

        forum_companies: List[Company] = []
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
        companies: List[Company] = list(famiqs_companies)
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

        # Merge live-search companies after FAMIQS/forum records. Existing
        # names win, so curated FAMIQS candidates keep priority.
        for lc in live_companies:
            key = lc.name.lower()
            if key not in existing_names:
                companies.append(lc)
                existing_names.add(key)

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
            by_country: Dict[str, List[Company]] = defaultdict(list)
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
        for c in all_companies_sorted:
            _ensure_url_fallbacks(c, scenario.product_need)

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
                        "lat": getattr(c, "lat", None),
                        "lng": getattr(c, "lng", None),
                        "website_url": getattr(c, "website_url", None)
                        or (str(c.website) if c.website else None),
                        "product_url": getattr(c, "product_url", None),
                        "product_local_name": getattr(c, "product_local_name", None),
                        "exclusivity_candidate": getattr(
                            c,
                            "exclusivity_candidate",
                            None,
                        ),
                        "production_capacity_tons_year": getattr(
                            c,
                            "production_capacity_tons_year",
                            None,
                        ),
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
                "search_sources_used": (
                    ["famiqs"]
                    + (["forum"] if forum_company_dicts else [])
                    + (["live_search"] if live_profiles else [])
                ),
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
