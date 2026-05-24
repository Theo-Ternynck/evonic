from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class ExtractionNormalizationAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("extraction_normalization")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        return self.result(
            status="planned",
            result={"entities": [], "documents_processed": 0},
            confidence=0.4,
            next_actions=["Implement HTML, PDF, and spreadsheet extraction adapters."],
        )

