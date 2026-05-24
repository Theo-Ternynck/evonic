from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class ExtractionNormalizationAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("extraction_normalization")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        dataset = context.get("phase1_dataset")
        entity_count = len(dataset.companies) if dataset else 0
        return self.result(
            status="completed" if dataset else "planned",
            result={
                "entities_extracted": entity_count,
                "documents_processed": 1 if dataset else 0,
                "source": "FAMIQS Excel + News sites",
            },
            confidence=0.8 if dataset else 0.4,
            next_actions=[] if dataset else ["Implement HTML, PDF, and spreadsheet extraction adapters."],
        )
