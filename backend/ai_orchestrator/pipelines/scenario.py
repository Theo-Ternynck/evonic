from typing import Optional

from ai_orchestrator.agents.base import AgentContext
from ai_orchestrator.agents.orchestrator import SupervisorOrchestrator
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class ScenarioPipeline:
    def __init__(self, orchestrator: Optional[SupervisorOrchestrator] = None) -> None:
        self.orchestrator = orchestrator or SupervisorOrchestrator()

    async def run(self, scenario: ScenarioRequest) -> AgentResult:
        return await self.orchestrator.run(scenario, AgentContext())
