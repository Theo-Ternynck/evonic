from typing import List

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, ScenarioRequest


class EvidenceQAAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("evidence_qa")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        partner = context.get("partner_matching", {}).get("result", {})
        shortlist = partner.get("shortlist", [])
        missing: List[str] = []
        if not shortlist:
            missing.append("Partner shortlist is empty.")
        elif not any(item.get("evidence") for item in shortlist):
            missing.append("Shortlist entries lack citation evidence.")

        return self.result(
            status="requires_review" if missing else "passed",
            result={"missing": missing, "reviewed_partners": len(shortlist)},
            confidence=0.55 if missing else 0.82,
            risks=missing,
            next_actions=["Human approval before external partner outreach."]
            if not missing
            else ["Gather FAMIQS certificate URLs or crawl supplier sites."],
        )
