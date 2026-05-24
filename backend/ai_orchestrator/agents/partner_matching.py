from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest
from ai_orchestrator.services.market_index import MarketIndexService, scenario_keywords


class PartnerMatchingAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("partner_matching")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        service: MarketIndexService = context.get("market_index") or MarketIndexService()
        keywords = scenario_keywords(scenario)
        shortlist = service.rank_partners(scenario, top_n=10)
        avg_confidence = (
            sum(item.score for item in shortlist) / len(shortlist) if shortlist else 0.0
        )
        return self.result(
            status="completed" if shortlist else "partial",
            result={
                "scenario_id": scenario.scenario_id,
                "search_keywords": keywords,
                "criteria_summary": {
                    "product_need": scenario.product_need,
                    "specifications": scenario.specifications,
                    "target_markets": [
                        m.model_dump(mode="json") for m in scenario.target_markets
                    ],
                    "constraints": scenario.constraints,
                },
                "shortlist": [item.model_dump(mode="json") for item in shortlist],
                "candidate_count": len(shortlist),
            },
            confidence=min(0.85, 0.5 + avg_confidence / 2),
            risks=[] if shortlist else ["No partners matched scenario keywords in Phase 1 index."],
            next_actions=[]
            if shortlist
            else ["Expand keyword mapping or ingest additional certification sources."],
        )
