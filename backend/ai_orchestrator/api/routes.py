from pathlib import Path

import yaml
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ai_orchestrator.agents.base import AgentContext
from ai_orchestrator.agents.orchestrator import SupervisorOrchestrator
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import AgentResult, Phase1IngestionSummary, ScenarioRequest
from ai_orchestrator.pipelines.ingestion import IngestionPipeline

_DEFAULT_EXCEL_PATH = (
    Path(__file__).resolve().parents[2] / "Data_Sources.xlsx"
)

router = APIRouter(prefix="/v1")
_CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


@router.get("/challenges")
async def list_challenges() -> dict:
    path = _CONFIG_DIR / "demo_challenges.yaml"
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@router.get("/phase1/stats", response_model=Phase1IngestionSummary)
async def phase1_stats() -> Phase1IngestionSummary:
    pipeline = IngestionPipeline()
    dataset = pipeline.build_dataset_from_excel(excel_path=_DEFAULT_EXCEL_PATH)
    return pipeline.run_phase1(dataset, get_settings(), dry_run=True)


@router.post("/scenarios/run", response_model=AgentResult)
async def run_scenario(request: ScenarioRequest) -> AgentResult:
    orchestrator = SupervisorOrchestrator()
    return await orchestrator.run(request, AgentContext())


class Phase1IngestionRequest(BaseModel):
    excel_path: str = Field(
        default=str(_DEFAULT_EXCEL_PATH)
    )
    news_sites_sheet: str = "News sites"
    famiqs_sheet: str = "FAMIQS-Export"
    dry_run: bool = False
    write_postgres: bool = True
    write_neo4j: bool = True
    write_qdrant: bool = True


@router.post("/ingestion/phase1", response_model=Phase1IngestionSummary)
async def ingest_phase1(request: Phase1IngestionRequest) -> Phase1IngestionSummary:
    pipeline = IngestionPipeline()
    dataset = pipeline.build_dataset_from_excel(
        excel_path=Path(request.excel_path),
        news_sites_sheet=request.news_sites_sheet,
        famiqs_sheet=request.famiqs_sheet,
    )
    return pipeline.run_phase1(
        dataset,
        get_settings(),
        dry_run=request.dry_run,
        write_postgres=request.write_postgres,
        write_neo4j=request.write_neo4j,
        write_qdrant=request.write_qdrant,
    )
