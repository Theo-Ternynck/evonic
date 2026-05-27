import logging

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import AgentResult, ScenarioRequest
from ai_orchestrator.forum_crawler import FORUM_SOURCES, crawl_forums
from ai_orchestrator.services.market_index import load_phase1_dataset

logger = logging.getLogger(__name__)


class SourceDiscoveryAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("source_discovery")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        dataset = context.get("phase1_dataset") or load_phase1_dataset()
        db_sources = [
            {"url": site.url, "sector": site.sector, "region": site.region}
            for site in dataset.source_sites[:20]
        ]

        spec = scenario.specifications[0] if scenario.specifications else ""
        forum_companies: list = []

        live_discovery_enabled = get_settings().enable_live_source_discovery
        if live_discovery_enabled and scenario.product_need:
            try:
                forum_companies = await crawl_forums(scenario.product_need, spec)
            except Exception as e:
                logger.warning("Forum crawl error: %s", e)

        return self.result(
            status="completed",
            result={
                "seed_source_count": len(dataset.source_sites),
                "sources": db_sources,
                "sources_crawled": len(FORUM_SOURCES) if live_discovery_enabled else 0,
                "sources_searched": (
                    [s["name"] for s in FORUM_SOURCES]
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
