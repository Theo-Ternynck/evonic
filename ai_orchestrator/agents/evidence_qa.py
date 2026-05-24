from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class EvidenceQAAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("evidence_qa")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        missing = []
        if not context.get("evidence"):
            missing.append("No evidence records attached to the draft output.")
        return self.result(
            status="requires_review" if missing else "passed",
            result={"missing": missing},
            confidence=0.5 if missing else 0.8,
            risks=missing,
            next_actions=["Block unsupported recommendations until citations are attached."],
        )

