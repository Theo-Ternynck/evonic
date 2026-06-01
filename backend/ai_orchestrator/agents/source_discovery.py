import asyncio
import logging

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import AgentResult, ScenarioRequest
from ai_orchestrator.forum_crawler import curated_sources, crawl_forums
from ai_orchestrator.services.market_index import load_phase1_dataset

logger = logging.getLogger(__name__)


class SourceDiscoveryAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("source_discovery")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        dataset = context.get("phase1_dataset") or load_phase1_dataset()
        db_sources = [
            {
                "url": site.url,
                "sector": site.sector,
                "region": site.region,
                "language": site.language,
                "priority": site.priority,
            }
            for site in sorted(dataset.source_sites, key=lambda item: item.priority)[:20]
        ]
        prioritized_sources = curated_sources(dataset.source_sites)

        spec = scenario.specifications[0] if scenario.specifications else ""
        forum_companies: list = []

        live_discovery_enabled = get_settings().enable_live_source_discovery
        if live_discovery_enabled and scenario.product_need:
            try:
                forum_companies = await asyncio.wait_for(
                    crawl_forums(
                        scenario.product_need,
                        spec,
                        source_sites=dataset.source_sites,
                        max_sources=3,
                        max_pages_per_source=5,
                    ),
                    timeout=60.0,
                )
            except asyncio.TimeoutError:
                logger.warning("Forum discovery timed out for %s", scenario.product_need)
            except Exception as e:
                logger.warning("Forum crawl error: %s", e)

        return self.result(
            status="completed",
            result={
                "seed_source_count": len(dataset.source_sites),
                "sources": db_sources,
                "sources_crawled": min(3, len(prioritized_sources))
                if live_discovery_enabled
                else 0,
                "sources_searched": (
                    [s["name"] for s in prioritized_sources[:3]]
                    if live_discovery_enabled
                    else []
                ),
                "source_urls_searched": (
                    [s["url"] for s in prioritized_sources[:3]]
                    if live_discovery_enabled
                    else []
                ),
                "forum_companies_found": len(forum_companies),
                "forum_companies": forum_companies,
            },
            confidence=0.75 if not forum_companies else 0.85,
            next_actions=[
                "Schedule crawl jobs for allowlisted domains (Phase 2)."
                if not forum_companies
                else f"Classify {len(forum_companies)} forum companies via entity resolution."
            ],
        )
