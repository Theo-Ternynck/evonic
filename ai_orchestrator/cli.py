import argparse
import asyncio
import json
from pathlib import Path

from ai_orchestrator.agents.base import AgentContext
from ai_orchestrator.agents.orchestrator import SupervisorOrchestrator
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import DistributionVolume, ScenarioRequest
from ai_orchestrator.pipelines.ingestion import IngestionPipeline

_DEFAULT_EXCEL_PATH = Path(__file__).resolve().parents[1] / "Data_Sources.xlsx"


def run_demo_scenario() -> None:
    """Run the scaffolded agent workflow for a demo scenario."""
    scenario = ScenarioRequest(
        scenario_id="speocare_t60_supplier",
        title="New supplier for SpeoCare T60",
        product_need="Tributyrin product",
        specifications=["Minimum 60 percent tributyrin content"],
        target_markets=[
            DistributionVolume(country_or_region="US", tons_per_year=1000),
            DistributionVolume(country_or_region="EU", tons_per_year=500),
            DistributionVolume(country_or_region="India", tons_per_year=500),
            DistributionVolume(country_or_region="South Africa", tons_per_year=100),
        ],
    )

    result = asyncio.run(SupervisorOrchestrator().run(scenario, AgentContext()))
    print(json.dumps(result.model_dump(mode="json"), indent=2))


def ingest_phase1(args: argparse.Namespace) -> None:
    """Run Phase 1 ingestion from the provided Excel data source."""
    pipeline = IngestionPipeline()
    dataset = pipeline.build_dataset_from_excel(
        excel_path=args.excel_path,
        news_sites_sheet=args.news_sites_sheet,
        famiqs_sheet=args.famiqs_sheet,
    )
    summary = pipeline.run_phase1(
        dataset,
        get_settings(),
        dry_run=args.dry_run,
        write_postgres=not args.no_postgres,
        write_neo4j=not args.no_neo4j,
        write_qdrant=not args.no_qdrant,
    )
    print(json.dumps(summary.model_dump(mode="json"), indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Orchestrator command line tools.")
    subcommands = parser.add_subparsers(dest="command", required=True)

    subcommands.add_parser("run-demo-scenario", help="Run the scaffolded demo scenario.")

    ingest = subcommands.add_parser("ingest-phase1", help="Run Phase 1 ingestion.")
    ingest.add_argument(
        "--excel-path",
        type=Path,
        default=_DEFAULT_EXCEL_PATH,
        help="Path to the Phase 1 Excel workbook (default: Data_Sources.xlsx in project root).",
    )
    ingest.add_argument("--news-sites-sheet", default="News sites")
    ingest.add_argument("--famiqs-sheet", default="FAMIQS-Export")
    ingest.add_argument("--dry-run", action="store_true")
    ingest.add_argument("--no-postgres", action="store_true")
    ingest.add_argument("--no-neo4j", action="store_true")
    ingest.add_argument("--no-qdrant", action="store_true")
    return parser


def app() -> None:
    args = build_parser().parse_args()
    if args.command == "run-demo-scenario":
        run_demo_scenario()
    elif args.command == "ingest-phase1":
        ingest_phase1(args)


if __name__ == "__main__":
    app()
