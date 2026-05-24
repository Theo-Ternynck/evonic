from pathlib import Path

import pytest

from ai_orchestrator.agents.base import AgentContext
from ai_orchestrator.agents.orchestrator import SupervisorOrchestrator
from ai_orchestrator.domain import ScenarioRequest
from ai_orchestrator.pipelines.ingestion import IngestionPipeline


@pytest.mark.asyncio
async def test_orchestrator_returns_agent_results() -> None:
    scenario = ScenarioRequest(
        scenario_id="test",
        title="Find supplier",
        product_need="Formic acid",
    )
    result = await SupervisorOrchestrator().run(scenario, AgentContext())
    assert result.status == "completed"
    assert result.result["scenario_id"] == "test"
    assert len(result.result["agent_results"]) == 7


@pytest.mark.asyncio
async def test_demo_scenario_returns_partner_shortlist() -> None:
    scenario = ScenarioRequest(
        scenario_id="speocare_t60_supplier",
        title="New supplier for SpeoCare T60",
        product_need="Tributyrin product",
        specifications=["Minimum 60 percent tributyrin content"],
    )
    result = await SupervisorOrchestrator().run(scenario, AgentContext())
    partner = next(
        r for r in result.result["agent_results"] if r["agent_name"] == "partner_matching"
    )
    assert partner["status"] == "completed"
    assert len(partner["result"]["shortlist"]) > 0


def test_phase1_csv_ingestion_builds_canonical_dataset() -> None:
    pipeline = IngestionPipeline()
    dataset = pipeline.build_dataset_from_csvs(
        news_sites_csv=Path("outputs/architecture-source-extract/News_sites.csv"),
        famiqs_csv=Path("outputs/architecture-source-extract/FAMIQS-Export.csv"),
    )
    assert len(dataset.source_sites) == 79
    assert len(dataset.companies) > 1600
    assert len(dataset.ingredients) > 7000
    assert len(dataset.relationships) > 30000
