import csv
from pathlib import Path
from typing import Dict, List

from ai_orchestrator.domain import FamiqsCertificationRow, SourceSite
from ai_orchestrator.services.normalization import clean_text


class SpreadsheetSourceLoader:
    def load_news_sites(self, path: Path, sheet_name: str = "News sites") -> List[SourceSite]:
        if path.suffix.lower() == ".xlsx":
            rows = self._read_xlsx_sheet(path, sheet_name)
        else:
            rows = self._read_csv(path)
        return [self._source_site(row) for row in rows if clean_text(row.get("Websites to crawl"))]

    def load_famiqs_rows(
        self,
        path: Path,
        sheet_name: str = "FAMIQS-Export",
    ) -> List[FamiqsCertificationRow]:
        if path.suffix.lower() == ".xlsx":
            rows = self._read_xlsx_sheet(path, sheet_name)
        else:
            rows = self._read_csv(path)
        return [self._famiqs_row(row) for row in rows if clean_text(row.get("Site-Name"))]

    def _read_csv(self, path: Path) -> List[Dict[str, str]]:
        with path.open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    def _read_xlsx_sheet(self, path: Path, sheet_name: str) -> List[Dict[str, str]]:
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            sheet = workbook[sheet_name]
            rows = sheet.iter_rows(values_only=True)
            headers = [str(cell).strip() if cell is not None else "" for cell in next(rows)]
            result = []
            for row in rows:
                record = {}
                for index, value in enumerate(row):
                    header = headers[index] if index < len(headers) else ""
                    if not header and value is None:
                        continue
                    key = header or f"__extra_{index}"
                    record[key] = "" if value is None else str(value)
                if any(clean_text(value) for value in record.values()):
                    result.append(record)
            return result
        finally:
            workbook.close()

    def _source_site(self, row: Dict[str, str]) -> SourceSite:
        priority = 0 if any("FOCUS" in str(value).upper() for value in row.values()) else 100
        return SourceSite(
            url=clean_text(row.get("Websites to crawl")) or "",
            sector=clean_text(row.get("Sector")),
            region=clean_text(row.get("Region") or row.get("Region ")),
            language=clean_text(row.get("Language")),
            priority=priority,
        )

    def _famiqs_row(self, row: Dict[str, str]) -> FamiqsCertificationRow:
        return FamiqsCertificationRow(
            primary_key=clean_text(row.get("Primary-Key")) or "",
            secondary_key=clean_text(row.get("Secondary-Key")) or "",
            ingredient_name=clean_text(row.get("Ingredients")) or "NO INGREDIENTS",
            site_name=clean_text(row.get("Site-Name")) or "UNKNOWN COMPANY",
            site_type=clean_text(row.get("Type")),
            country=clean_text(row.get("Country")),
            city=clean_text(row.get("City")),
            certificate_url=clean_text(row.get("FAMIQS-Website")),
        )
