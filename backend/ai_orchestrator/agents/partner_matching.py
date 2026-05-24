from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class PartnerMatchingAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("partner_matching")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        return self.result(
            status="planned",
            result={"scenario_id": scenario.scenario_id, "shortlist": []},
            confidence=0.4,
            risks=["No candidate retrieval or scoring implementation yet."],
            next_actions=["Implement weighted scoring using product, certification, geography, and evidence."],
        )

