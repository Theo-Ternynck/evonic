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
from ai_orchestrator.services.market_index import (
    MarketIndexService,
    build_company_candidates,
    scenario_keywords,
)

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
        shortlist = service.rank_partners(scenario, top_n=50)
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
                    timeout=45.0,
                )
            except asyncio.TimeoutError:
                logger.warning("Live search timed out for %s", scenario.product_need)
            except Exception as exc:
                logger.warning("Live search failed for %s: %s", scenario.product_need, exc)
        live_companies = [_company_from_live_profile(profile) for profile in live_profiles]

        # Build keyword-relevant companies from Phase 1 with product data intact.
        # The extraction agent can enrich type/tags/relationships, but scoring
        # remains owned by PartnerScorer so generic producers do not all inherit
        # the same entity-classification score.
        dataset = context.get("phase1_dataset") or getattr(service, "dataset", None)
        famiqs_companies: list[Company] = []
        if dataset:
            famiqs_companies = build_company_candidates(dataset, scenario, limit=200)
            classified_by_name: dict[str, Company] = {
                c.name.casefold(): c
                for c in context.get("classified_companies", [])
                if isinstance(c, Company)
            }
            for company in famiqs_companies:
                classified = classified_by_name.get(company.name.casefold())
                if classified:
                    if classified.entity_type and classified.entity_type != "unknown":
                        company.entity_type = classified.entity_type
                    if classified.tags:
                        company.tags = list(dict.fromkeys(company.tags + classified.tags))
                    if classified.relationships:
                        company.relationships = classified.relationships
                    company.partner_count_estimate = classified.partner_count_estimate
                    company.has_exclusive_partner = classified.has_exclusive_partner
                    company.exclusive_partner_name = classified.exclusive_partner_name
                    company.exclusive_partner_market = classified.exclusive_partner_market
                company.score = 0

        if not famiqs_companies:
            for classified in context.get("classified_companies", []):
                if isinstance(classified, Company):
                    classified.score = 0
                    famiqs_companies.append(classified)
                else:
                    company = Company(
                        name=classified.name,
                        country=classified.country or "",
                    )
                    company.city = classified.city
                    company.source = "famiqs"
                    company.tags = ["FAMIQS"]
                    company.score = 0
                    famiqs_companies.append(company)

        forum_company_dicts: List[dict] = (
            context.get("source_discovery", {}).get("result", {}).get("forum_companies", [])
        )

        forum_companies: List[Company] = []
        for forum_company in forum_company_dicts:
            relevance = forum_company.get("relevance", "low")
            company = Company(
                name=forum_company.get("company_name", "Unknown"),
                country=forum_company.get("country") or "",
            )
            company.source = "forum"
            company.source_url = forum_company.get("source_url")
            company.entity_type = forum_company.get("role_in_context", "unknown")
            company.relationships = forum_company.get("relationships", [])
            company.evidence = [
                Evidence(
                    source_url=forum_company.get("source_url"),
                    source_name=forum_company.get("source_name", "forum"),
                    quote_or_fact=f"Mentioned in industry news ({relevance} relevance to query)",
                    confidence=0.7 if relevance == "high" else 0.55,
                )
            ]
            # Store relevance so the scoring step can use it
            company._forum_relevance = relevance  # type: ignore[attr-defined]
            forum_companies.append(company)

        companies: List[Company] = list(famiqs_companies)
        existing_names = {company.name.lower() for company in companies}
        for forum_company in forum_companies:
            key = forum_company.name.lower()
            if key not in existing_names:
                companies.append(forum_company)
                existing_names.add(key)
                continue

            for existing in companies:
                if existing.name.lower() == key:
                    existing.evidence.extend(forum_company.evidence)
                    existing.relationships.extend(forum_company.relationships)
                    if forum_company.source_url:
                        existing.source_url = forum_company.source_url
                    break

        # Merge live-search companies after FAMIQS/forum records. Existing
        # names win, so curated FAMIQS candidates keep priority.
        for live_company in live_companies:
            key = live_company.name.lower()
            if key not in existing_names:
                companies.append(live_company)
                existing_names.add(key)

        shortlist_by_name = {score.company_name.casefold(): score for score in shortlist}
        for company in companies:
            key = company.name.casefold()
            if key in shortlist_by_name:
                score = shortlist_by_name[key]
                company.score = int(round(score.score * 100))
                if score.rationale:
                    company.tags = list(dict.fromkeys(company.tags + score.rationale[:2]))
                if not company.evidence and score.evidence:
                    company.evidence = score.evidence
            elif company.source == "forum":
                # Forum-crawled companies not in FAMIQS: give a baseline score so
                # they appear in "candidates" (> 40 threshold) as market intelligence.
                forum_relevance = getattr(company, "_forum_relevance", "low")
                relevance_bonus = {"high": 20, "medium": 10, "low": 0}.get(forum_relevance, 0)
                company.score = 45 + relevance_bonus
                tag = f"Found in industry news (relevance: {forum_relevance})"
                if tag not in company.tags:
                    company.tags = list(dict.fromkeys(["WEB_CRAWL", tag] + company.tags))

        if not any(getattr(company, "relationships", []) for company in companies):
            by_country: Dict[str, List[Company]] = defaultdict(list)
            for company in companies:
                country_key = (company.country or "").strip()
                if country_key:
                    by_country[country_key].append(company)
            for country, members in by_country.items():
                members_sorted = sorted(members, key=lambda item: item.score, reverse=True)[:6]
                for index in range(len(members_sorted) - 1):
                    company = members_sorted[index]
                    related = members_sorted[index + 1]
                    company.relationships.append(
                        {
                            "related_company": related.name,
                            "relationship_type": "same_country_cluster",
                            "evidence": f"Both companies operate in {country}",
                            "quality": "derived",
                        }
                    )

        seen_names: set[str] = set()
        all_companies_sorted: list[Company] = []
        for company in sorted(companies, key=lambda item: item.score, reverse=True):
            key = company.name.casefold()
            if key in seen_names:
                continue
            seen_names.add(key)
            _ensure_url_fallbacks(company, scenario.product_need)
            all_companies_sorted.append(company)

        max_candidates = int(context.get("max_candidates") or 50)
        max_intel = int(context.get("max_intel") or 25)
        candidates = [
            company for company in all_companies_sorted if company.score > 40
        ][:max_candidates]
        intel = [
            company for company in all_companies_sorted if company.score <= 40
        ][:max_intel]
        visible_companies = candidates + intel

        graph_data = build_graph_data(visible_companies)

        avg_confidence = (
            sum(item.score for item in shortlist) / len(shortlist) if shortlist else 0.0
        )

        return self.result(
            status="completed" if shortlist or candidates else "partial",
            result={
                "scenario_id": scenario.scenario_id,
                "search_keywords": keywords,
                "criteria_summary": {
                    "product_need": scenario.product_need,
                    "specifications": scenario.specifications,
                    "target_markets": [m.model_dump(mode="json") for m in scenario.target_markets],
                    "constraints": scenario.constraints,
                },
                "shortlist": [item.model_dump(mode="json") for item in shortlist],
                "candidate_count": len(candidates),
                "candidates": [
                    {
                        "company": company.name,
                        "country": company.country,
                        "score": company.score,
                        "entity_type": company.entity_type,
                        "tags": company.tags,
                        "is_open": company.is_open_for_partnership,
                        "partner_count": company.partner_count_estimate,
                        "rationale": f"Score {company.score}: {', '.join(company.tags)}",
                        "source": company.source,
                        "source_url": company.source_url,
                        "products": [product.name for product in company.products[:3]],
                        "relationships": company.relationships,
                        "production_location": company.production_location,
                        "lat": getattr(company, "lat", None),
                        "lng": getattr(company, "lng", None),
                        "website_url": getattr(company, "website_url", None)
                        or (str(company.website) if company.website else None),
                        "product_url": getattr(company, "product_url", None),
                        "product_local_name": getattr(company, "product_local_name", None),
                        "exclusivity_candidate": getattr(
                            company,
                            "exclusivity_candidate",
                            None,
                        ),
                        "production_capacity_tons_year": getattr(
                            company,
                            "production_capacity_tons_year",
                            None,
                        ),
                    }
                    for company in candidates
                ],
                "intel": [
                    {
                        "company": company.name,
                        "country": company.country,
                        "score": company.score,
                        "entity_type": company.entity_type,
                        "tags": company.tags,
                        "rationale": f"Score {company.score}: {', '.join(company.tags)}",
                        "intel_value": (
                            "Distributor - reveals who the producer behind it is"
                            if any(t in ("DISTRIBUTOR", "TRADER") for t in company.tags)
                            else "Competitor - shows where market is contested"
                            if "COMPETITOR" in company.tags
                            else "Locked - shows who holds this territory"
                        ),
                        "relationships": company.relationships,
                    }
                    for company in intel
                ],
                "graph_data": graph_data,
                "search_sources_used": (
                    ["famiqs"]
                    + (["forum"] if forum_company_dicts else [])
                    + (["live_search"] if live_profiles else [])
                ),
                "total_found": len(all_companies_sorted),
                "open_for_partnership": len(
                    [company for company in candidates if company.is_open_for_partnership]
                ),
            },
            confidence=min(0.85, 0.5 + avg_confidence / 2),
            risks=[] if (shortlist or candidates) else [
                "No partners matched scenario keywords in Phase 1 index."
            ],
            next_actions=[] if (shortlist or candidates) else [
                "Expand keyword mapping or ingest additional certification sources."
            ],
        )
