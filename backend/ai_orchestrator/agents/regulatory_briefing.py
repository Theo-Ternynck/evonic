from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, BriefingPackage, ScenarioRequest


class RegulatoryBriefingAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("regulatory_briefing")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        partner_step = context.get("partner_matching", {})
        shortlist = partner_step.get("result", {}).get("shortlist", [])

        required_documents = [
            "Safety Data Sheet (SDS)",
            "Technical Data Sheet (TDS)",
            "Product information brochure",
            "Product label images (if available)",
            "Feed additive registration status (EU/US/CN)",
            "HS code for tariff classification",
        ]
        regulatory_checks = [
            "EU Feed Additives Register",
            "US FDA Food Substances / GRAS references",
            "China MARA feed additive catalog alignment",
        ]
        open_questions = [
            "Confirm maximum inclusion rate per target species.",
            "Verify contaminant limits vs internal quality standards.",
        ]
        if not shortlist:
            open_questions.append(
                "Identify at least one certified manufacturing site before briefing."
            )

        briefing = BriefingPackage(
            scenario_id=scenario.scenario_id,
            summary=(
                f"Expert briefing package for {scenario.title}: "
                f"{len(shortlist)} ranked partner(s) from FAMIQS Phase 1 index."
            ),
            required_documents=required_documents,
            regulatory_checks=regulatory_checks,
            open_questions=open_questions,
        )

        return self.result(
            status="completed",
            result=briefing.model_dump(mode="json"),
            confidence=0.7 if shortlist else 0.5,
            next_actions=["Collect SDS/TDS from partner websites or direct outreach."],
        )
