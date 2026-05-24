from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class SourceDiscoveryAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("source_discovery")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        sources = context.get("seed_sources", [])
        return self.result(
            status="planned",
            result={"seed_source_count": len(sources), "sources": sources[:10]},
            confidence=0.6,
            next_actions=["Implement source loading, crawl scheduling, and source expansion."],
        )

