from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.domain import AgentResult, BusinessScenario, ScenarioRequest


class ScenarioLandedCostAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("scenario_landed_cost")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        partner_step = context.get("partner_matching", {})
        shortlist = partner_step.get("result", {}).get("shortlist", [])
        top_partner = shortlist[0]["company_name"] if shortlist else "TBD supplier"

        setups = [
            ("trade_good", "Import finished product", 1.0),
            ("toll_manufacturing", "Contract manufacturing at partner site", 0.92),
            ("joint_development", "Co-develop formulation with partner", 1.08),
            ("own_production", "Evonik-owned production asset", 1.15),
        ]
        scenarios: list[BusinessScenario] = []
        for setup_type, label, index in setups:
            assumptions = [
                f"Relative landed-cost index vs trade-good baseline: {index:.2f}",
                f"Primary partner assumption: {top_partner}",
                "Tariffs and freight estimated from industry indices (MVP).",
            ]
            scenarios.append(
                BusinessScenario(
                    name=label,
                    setup_type=setup_type,
                    target_markets=scenario.target_markets,
                    landed_cost_assumptions=assumptions,
                    risks=["Indices only — not supplier-specific quotes."],
                )
            )

        return self.result(
            status="completed",
            result={
                "scenario_options": [s.model_dump(mode="json") for s in scenarios],
            },
            confidence=0.65 if shortlist else 0.45,
            next_actions=["Refine with HS codes and country tariff tables in Phase 3."],
        )
