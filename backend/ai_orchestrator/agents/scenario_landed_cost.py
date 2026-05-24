from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class ScenarioLandedCostAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("scenario_landed_cost")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        return self.result(
            status="planned",
            result={"scenario_options": []},
            confidence=0.4,
            next_actions=["Implement setup options, tariff lookup, logistics assumptions, and cost comparison."],
        )

