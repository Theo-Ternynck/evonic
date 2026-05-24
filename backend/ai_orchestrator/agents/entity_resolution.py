from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class EntityResolutionAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("entity_resolution")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        dataset = context.get("phase1_dataset")
        rel_count = len(dataset.relationships) if dataset else 0
        return self.result(
            status="completed" if dataset else "planned",
            result={
                "resolved_entities": len(dataset.companies) if dataset else 0,
                "relationships": rel_count,
            },
            confidence=0.75 if dataset else 0.4,
            next_actions=[] if dataset else ["Implement deduplication and graph writes."],
        )
