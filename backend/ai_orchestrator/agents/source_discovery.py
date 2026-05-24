from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest
from ai_orchestrator.services.market_index import load_phase1_dataset


class SourceDiscoveryAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("source_discovery")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        dataset = context.get("phase1_dataset") or load_phase1_dataset()
        sources = [
            {"url": site.url, "sector": site.sector, "region": site.region}
            for site in dataset.source_sites[:20]
        ]
        return self.result(
            status="completed",
            result={
                "seed_source_count": len(dataset.source_sites),
                "sources": sources,
            },
            confidence=0.75,
            next_actions=["Schedule crawl jobs for allowlisted domains (Phase 2)."],
        )
