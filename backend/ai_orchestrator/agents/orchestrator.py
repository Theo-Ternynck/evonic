from typing import List

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.agents.entity_resolution import EntityResolutionAgent
from ai_orchestrator.agents.evidence_qa import EvidenceQAAgent
from ai_orchestrator.agents.extraction import ExtractionNormalizationAgent
from ai_orchestrator.agents.partner_matching import PartnerMatchingAgent
from ai_orchestrator.agents.regulatory_briefing import RegulatoryBriefingAgent
from ai_orchestrator.agents.scenario_landed_cost import ScenarioLandedCostAgent
from ai_orchestrator.agents.source_discovery import SourceDiscoveryAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest
from ai_orchestrator.services.market_index import MarketIndexService, load_phase1_dataset


class SupervisorOrchestrator(BaseAgent):
    def __init__(self) -> None:
        super().__init__("supervisor_orchestrator")
        self.agents: List[BaseAgent] = [
            SourceDiscoveryAgent(),
            ExtractionNormalizationAgent(),
            EntityResolutionAgent(),
            PartnerMatchingAgent(),
            ScenarioLandedCostAgent(),
            RegulatoryBriefingAgent(),
            EvidenceQAAgent(),
        ]

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        results = []
        working_context = AgentContext(context)
        # Pre-load the Phase 1 dataset so all agents can access it
        dataset = load_phase1_dataset()
        working_context["phase1_dataset"] = dataset
        working_context["market_index"] = MarketIndexService(dataset)
        for agent in self.agents:
            result = await agent.run(scenario, working_context)
            results.append(result.model_dump(mode="json"))
            working_context[agent.name] = result.model_dump(mode="json")

        return self.result(
            status="completed",
            result={"scenario_id": scenario.scenario_id, "agent_results": results},
            confidence=min((item["confidence"] for item in results), default=0.5),
            next_actions=["Enable Phase 2 web crawl and vector retrieval for richer evidence."],
        )
