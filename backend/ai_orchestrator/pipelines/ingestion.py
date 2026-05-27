from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from ai_orchestrator.config import Settings
from ai_orchestrator.domain import Phase1Dataset, Phase1IngestionSummary
from ai_orchestrator.services.normalization import Phase1Normalizer
from ai_orchestrator.services.spreadsheet_loader import SpreadsheetSourceLoader
from ai_orchestrator.storage.graph import GraphRepository
from ai_orchestrator.storage.postgres import PostgresRepository
from ai_orchestrator.storage.vector import VectorRepository


@dataclass(frozen=True)
class IngestionPlan:
    seed_sources_count: int
    certification_rows_count: int
    next_steps: List[str]


class IngestionPipeline:
    def __init__(
        self,
        loader: Optional[SpreadsheetSourceLoader] = None,
        normalizer: Optional[Phase1Normalizer] = None,
    ) -> None:
        self.loader = loader or SpreadsheetSourceLoader()
        self.normalizer = normalizer or Phase1Normalizer()

    def build_dataset_from_excel(
        self,
        excel_path: Path,
        news_sites_sheet: str = "News sites",
        famiqs_sheet: str = "FAMIQS-Export",
    ) -> Phase1Dataset:
        source_sites = self.loader.load_news_sites(excel_path, sheet_name=news_sites_sheet)
        famiqs_rows = self.loader.load_famiqs_rows(excel_path, sheet_name=famiqs_sheet)
        return self.normalizer.from_rows(source_sites=source_sites, famiqs_rows=famiqs_rows)

    def build_dataset_from_csvs(self, news_sites_csv: Path, famiqs_csv: Path) -> Phase1Dataset:
        source_sites = self.loader.load_news_sites(news_sites_csv)
        famiqs_rows = self.loader.load_famiqs_rows(famiqs_csv)
        return self.normalizer.from_rows(source_sites=source_sites, famiqs_rows=famiqs_rows)

    def run_phase1(
        self,
        dataset: Phase1Dataset,
        settings: Settings,
        *,
        dry_run: bool = False,
        write_postgres: bool = True,
        write_neo4j: bool = True,
        write_qdrant: bool = True,
    ) -> Phase1IngestionSummary:
        summary = Phase1IngestionSummary(
            source_sites=len(dataset.source_sites),
            companies=len(dataset.companies),
            ingredients=len(dataset.ingredients),
            relationships=len(dataset.relationships),
        )
        if dry_run:
            return summary

        if write_postgres:
            PostgresRepository(settings.postgres_dsn).write_phase1_dataset(dataset)
            summary.postgres_written = True
        if write_neo4j:
            GraphRepository(
                settings.neo4j_uri,
                settings.neo4j_user,
                settings.neo4j_password,
            ).write_phase1_dataset(dataset)
            summary.neo4j_written = True
        if write_qdrant:
            VectorRepository(settings.qdrant_url).write_phase1_dataset(dataset)
            summary.qdrant_written = True
        return summary


class PlanningIngestionPipeline:
    def __init__(self, loader: SpreadsheetSourceLoader) -> None:
        self.loader = loader

    def plan_from_csvs(self, news_sites_csv: Path, famiqs_csv: Path) -> IngestionPlan:
        seed_sources = self.loader.load_news_sites(news_sites_csv)
        certification_rows = self.loader.load_famiqs_rows(famiqs_csv)
        return IngestionPlan(
            seed_sources_count=len(seed_sources),
            certification_rows_count=len(certification_rows),
            next_steps=[
                "Persist raw source registry.",
                "Create canonical company and ingredient records.",
                "Write company-ingredient-certification relationships to graph.",
            ],
        )
