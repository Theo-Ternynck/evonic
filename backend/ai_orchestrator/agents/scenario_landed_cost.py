import logging

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.classify import build_scenarios_with_llm
from ai_orchestrator.domain import AgentResult, ScenarioRequest

logger = logging.getLogger(__name__)


class ScenarioLandedCostAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("scenario_landed_cost")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        partner_step = context.get("partner_matching", {})
        shortlist = partner_step.get("result", {}).get("shortlist", [])
        top_partner = shortlist[0]["company_name"] if shortlist else None

        # Build params dict from the scenario and context
        markets = [m.model_dump(mode="json") for m in scenario.target_markets]
        params = {
            "product_need": scenario.product_need,
            "specifications": scenario.specifications,
            "selected_company": top_partner or "TBD supplier",
            "supplier_country": context.get("supplier_country", ""),
            "production_location": context.get("production_location"),
            "target_markets": markets,
            "priority": context.get("priority", "lowest_cost"),
            "own_assets": context.get("own_assets", "unknown"),
            "hs_code": context.get("hs_code", "to be determined"),
        }

        # Guard: production_location required for meaningful scenarios
        if not params["production_location"]:
            return self.result(
                status="needs_input",
                result={
                    "question": (
                        "I need one more thing before I can build the scenarios: "
                        "what country is this product manufactured in? "
                        "(This determines the tariff rates for each target market.)"
                    ),
                    "missing_field": "production_location",
                    "scenario_options": self._static_scenarios(top_partner, scenario),
                },
                confidence=0.45 if not shortlist else 0.55,
                next_actions=["Collect production location from partner or public sources."],
            )

        try:
            scenarios_raw = build_scenarios_with_llm(params)
        except Exception as e:
            logger.warning("LLM scenario build failed: %s", e)
            scenarios_raw = f"[LLM unavailable — using static estimates] {e}"

        return self.result(
            status="completed",
            result={
                "scenarios_raw": scenarios_raw,
                "scenario_options": [
                    {
                        "rank": 1,
                        "raw": scenarios_raw,
                        "setup_type": "See analysis above",
                    }
                ],
                "production_location_used": params["production_location"],
                "priority_used": params["priority"],
                "assumptions_flagged": True,
            },
            confidence=0.75 if shortlist else 0.55,
            next_actions=["Review assumptions", "Validate tariff rates with supply chain team"],
        )

    def _static_scenarios(self, top_partner, scenario: ScenarioRequest) -> list:
        """Fallback static scenarios when LLM is unavailable or production_location missing."""
        setups = [
            ("trade_good", "Import finished product", 1.0),
            ("toll_manufacturing", "Contract manufacturing at partner site", 0.92),
            ("joint_development", "Co-develop formulation with partner", 1.08),
            ("own_production", "Evonik-owned production asset", 1.15),
        ]
        return [
            {
                "setup_type": st,
                "label": label,
                "cost_index": idx,
                "assumptions": [
                    f"Relative landed-cost index vs trade-good baseline: {idx:.2f}",
                    f"Primary partner assumption: {top_partner or 'TBD'}",
                    "Tariffs and freight estimated from industry indices (MVP).",
                ],
            }
            for st, label, idx in setups
        ]
