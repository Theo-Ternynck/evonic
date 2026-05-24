from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class EntityResolutionAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("entity_resolution")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        return self.result(
            status="planned",
            result={"resolved_entities": [], "relationships": []},
            confidence=0.4,
            next_actions=["Implement deduplication, ontology mapping, and graph relationship writes."],
        )

